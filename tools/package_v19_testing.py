#!/usr/bin/env python3
"""Prepare a hardware-unverified DM32 release suite from exact successful CI artifacts."""
import os, argparse, hashlib, json, pathlib, shutil, tarfile, zipfile

TAG="v1.9"
SOURCE=os.environ["GITHUB_SHA"]
WEB_SOURCE="ebefb5b94a770082dff88123ccb54f27ead325fa"
WEB_ZIP_SHA="6f36acba645f19bb8839a805c43c0dd5a3cebfbdd8b3e10163926a27ed31ccd7"
IMAGE="FrankenFox-DM32-v1.9-engineering.bin"
SIM="dm32-vk-ui-v1.9-engineering.tar.gz"
ASSETS={IMAGE,SIM,"manifest.json","resolved-features.json","prepared-source.tar.gz","DONOR-GPL-3.0.txt","RADIOFOUNDRY-LICENSE.txt","SHA256SUMS.txt"}
SIMFILES={"radio-ui.mjs","radio-ui.wasm","LICENSE.txt","DONOR-GPL-3.0.txt","release.json","SHA256SUMS.txt"}
def require(condition, message):
    if not condition: raise ValueError(message)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(path):
    return json.loads(path.read_text(encoding="utf-8"))
def write_json(path,value):
    path.write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")
def check_sums(root,names):
    sums={}
    for line in (root/"SHA256SUMS.txt").read_text().splitlines():
        h,n=line.split(maxsplit=1)
        require(n not in sums,"duplicate checksum")
        sums[n]=h
    require(set(sums)==names,"unexpected checksum list")
    for n,h in sums.items(): require(digest(root/n)==h,"checksum mismatch: "+n)
def make_sums(root):
    files=sorted(p for p in root.iterdir() if p.is_file() and p.name!="SHA256SUMS.txt")
    (root/"SHA256SUMS.txt").write_text("".join(digest(p)+"  "+p.name+"\n" for p in files))
def extract_sim(archive,dest):
    dest.mkdir(parents=True,exist_ok=True)
    with tarfile.open(archive,"r:gz") as t:
        seen=set()
        for member in t:
            name=member.name.removeprefix("./")
            if member.isdir() and name in (".",""):continue
            require(name in SIMFILES and name not in seen and member.isfile() and member.size<=25*1024*1024,"invalid simulator archive entry")
            seen.add(name)
            (dest/name).write_bytes(t.extractfile(member).read())
        require(seen==SIMFILES,"missing simulator assets")
    check_sums(dest,SIMFILES-{"SHA256SUMS.txt"})
def extract_web(archive,dest):
    dest.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        require(sum(i.file_size for i in z.infolist())<512*1024*1024,"oversized web suite")
        seen=set()
        for i in z.infolist():
            p=pathlib.PurePosixPath(i.filename)
            require(p.parts and p.parts[0]=="frankenfirmware" and ".." not in p.parts and "\\" not in i.filename and not p.is_absolute(),"invalid web path")
            require(i.filename not in seen and i.file_size<=25*1024*1024,"unexpected web entry")
            seen.add(i.filename)
            target=dest.joinpath(*p.parts)
            if i.is_dir():target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(z.read(i))
    return dest/"frankenfirmware"
def zip_dir(root,output):
    with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():z.write(p,p.relative_to(root).as_posix())
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--firmware",type=pathlib.Path,required=True);ap.add_argument("--web",type=pathlib.Path,required=True);ap.add_argument("--out",type=pathlib.Path,required=True);ap.add_argument("--work",type=pathlib.Path,required=True);args=ap.parse_args()
    fw=args.firmware;out=args.out;work=args.work
    require({p.name for p in fw.iterdir()}==ASSETS,"unexpected firmware artifact contents")
    check_sums(fw,{IMAGE,SIM,"manifest.json","resolved-features.json","prepared-source.tar.gz"})
    m=manifest(fw/"manifest.json");f=manifest(fw/"resolved-features.json")
    require(m["version"]=="v1.9-engineering" and m["source_commit"]==SOURCE and m["board"]=="dm32","incorrect firmware provenance")
    require(m["codec_included"] is False and m["hardware_tested"] is False and m["installable"] is False and m["bench_test_only"] is True,"invalid engineering flags")
    require(m.get("fox_hunt",{}).get("rx_only") is True and "FOX_HUNT" in m.get("signal_tools",[]) and m["fox_hunt"].get("history_samples")==60 and m["fox_hunt"].get("relative_reference") is True,"missing Fox Hunt provenance")
    require(m.get("spectrum",{}).get("bins")==21 and m["spectrum"]["rx_only"] is True, "missing spectrum provenance")
    require(m.get("rotary_encoder",{}).get("protocol")==1,"rotary encoder provenance missing")
    require(m["ff12_protocol"]==2 and m["legacy_channels"]==1024 and m["legacy_contacts"]==1024 and m["contact_bank_capacity"]==10000 and m["talkgroup_bank_capacity"]==10000,"capacity or protocol mismatch")
    require(0<m["bytes"]<=901120 and (fw/IMAGE).stat().st_size==m["bytes"] and digest(fw/IMAGE)==m["sha256"],"application mismatch")
    require(all(f.get(k)=="y" for k in ("P25","NXDN","YSF","M17","DSTAR","APRS","GPS","RSSI_GRAPH","MONITOR_SCAN")),"missing expected features")
    out.mkdir(parents=True);work.mkdir(parents=True)
    require(digest(args.web)==WEB_ZIP_SHA,"v1.8 recovery suite mismatch")
    suite=extract_web(args.web,work/"local")
    from v19_encoder_web import install
    install(suite)
    import subprocess
    for name in ("engineering.js","pistar-vk2fox.js","ff12-transfer.js"):
        path=suite/"engine/static/js/editor"/name
        subprocess.run(["node","--input-type=module","--check"],input=path.read_bytes(),check=True)
    subprocess.run(["node","tests/test_v19_encoder.mjs",str(suite/"engine/static/js/editor/ff12-transfer.js")],check=True)
    catalog=suite/"engine/firmware/releases.json"
    require(catalog.is_file() and (suite/"engine/flash/index.html").is_file() and (suite/"radio-ui.html").is_file(),"web suite missing entry points")
    transfer=suite/"engine/static/js/editor/ff12-transfer.js"
    require("Safe FF12/2 protocol required" in transfer.read_text(),"web suite lacks matching bank protocol")
    flasher=suite/"engine/static/js/flasher/app.js"
    require("Risk acknowledgement required" in flasher.read_text(),"loader risk gate missing")
    old=manifest(catalog)
    require(any(r.get("tag")=="v1.4" and r.get("installable") for r in old["releases"]),"v1.4 recovery option missing")
    recovery=next((r for r in old["releases"] if r.get("tag")=="v1.8-rc1" and r.get("installable")),None)
    require(recovery and recovery["sha256"]=="767bb58c94931f0a299df789d8797f511c2267c7e9a0cbaf2c39fc6ea66aedc6" and recovery["bytes"]==866792 and recovery["source_commit"]==WEB_SOURCE and digest(catalog.parent/recovery["file"])==recovery["sha256"],"verified v1.8 recovery image missing")
    recovery["stability"]="User verified v1.8 on DM-32UV; recovery baseline"
    sim_dir=suite/"radio-ui"
    shutil.rmtree(sim_dir)
    extract_sim(fw/SIM,sim_dir)
    sm=manifest(sim_dir/"release.json")
    require(sm["version"]=="v1.9-engineering" and sm["source_commit"]==SOURCE and sm["features"]==f,"simulator provenance mismatch")
    sm["version"]=TAG
    write_json(sim_dir/"release.json",sm);make_sums(sim_dir)
    name="FrankenFox-DM32-"+TAG+".bin"
    shutil.copy2(fw/IMAGE,catalog.parent/name)
    row={"tag":TAG,"stability":"EXPERIMENTAL — awaiting physical radio test","description":"Rotary encoder talkgroup selection (Channel/Auto/Talkgroup), 21-bin swept RSSI spectrum (250/500/1000 kHz), Fox Hunt (fixed frequency, live/peak RSSI, 60-sample history, relative reference, experimental LNA-off attenuation), Frequency Scan and RSSI Graph, FF12/2, AU APRS, 1024 legacy channels; back up and verify recovery before proceeding.","url":"https://github.com/VK2Fox/FrankenFox/releases/tag/"+TAG,"installable":True,"file":name,"bytes":m["bytes"],"sha256":m["sha256"],"source_commit":SOURCE,"contacts":1024}
    # Move all earlier images to an archive directory, with integrity checked and
    # a separate non-installable catalogue. Keep the v1.8 image untouched.
    archive=catalog.parent/"archive";archive.mkdir()
    archived=[]
    for previous in old["releases"]:
        if previous["tag"]==recovery["tag"]:continue
        src=catalog.parent/previous["file"]
        require(src.is_file() and digest(src)==previous["sha256"],"archive image mismatch: "+previous["tag"])
        shutil.move(src,archive/src.name)
        archived.append(dict(previous,installable=False,archived=True))
    write_json(archive/"releases.json",{"releases":archived})
    write_json(catalog,{"releases":[row,recovery],"archive":"archive/releases.json"})
    page=suite/"radio-ui.html"
    contents=page.read_text()
    import re
    contents,n=re.subn(r'radio-ui\.js\?v=[^"]+', "radio-ui.js?v="+SOURCE,contents)
    require(n==1,"simulator page stamp missing")
    page.write_text(contents)
    # Prominent local test notice; no changes to shared HamHub deployment.
    warning='<aside style="padding:12px;background:#422900;color:#fff">EXPERIMENTAL: FrankenFox v1.9 is not hardware-validated. Use compatible DM-32UV hardware only, complete backups and verified recovery. No automatic write.</aside>'
    for target in (suite/"index.html",suite/"engine/flash/index.html"):
        html=target.read_text()
        html=re.sub(r'<aside style="padding:12px;background:#422900;color:#fff">LOCAL ENGINEERING TEST: v1\.8-rc1[^<]*</aside>',"",html,count=1)
        html,n=re.subn(r"(<body\b[^>]*>)",lambda x:x.group(1)+warning,html,count=1,flags=re.I)
        require(n==1,"missing page body for test banner");target.write_text(html)
    readme=pathlib.Path(__file__).with_name("v19-test-readme.md")
    shutil.copy2(readme,suite/"TESTING.md")
    shutil.copy2(pathlib.Path("tools/ff12_serial.py"),suite/"ff12_serial.py")
    zip_dir(work/"local",out/"FrankenFox-v1.9-live-suite.zip")
    # Direct public download has a deliberately non-canonical name, so the
    # existing public release catalogue cannot auto-select it for flashing.
    shutil.copy2(fw/IMAGE,out/"FrankenFox-DM32-v1.9.bin")
    m.update(release_tag=TAG,installable=True,bench_test_only=False,hardware_tested=False,firmware_file="FrankenFox-DM32-v1.9.bin",engineering_source_run=int(os.environ["GITHUB_RUN_ID"]),web_source_run=52049625857,web_source_commit=WEB_SOURCE)
    write_json(out/"manifest.json",m)
    for n in ("resolved-features.json","prepared-source.tar.gz","DONOR-GPL-3.0.txt","RADIOFOUNDRY-LICENSE.txt"):shutil.copy2(fw/n,out/n)
    with tarfile.open(out/"dm32-vk-ui-v1.9.tar.gz","w:gz") as t:
        for p in sorted(sim_dir.iterdir()):t.add(p,arcname=p.name)
    shutil.copy2(readme,out/"TESTING.md")
    shutil.copy2("tools/ff12_serial.py",out/"ff12_serial.py")
    make_sums(out)
    print("Packaged exact CI build, hardware-unverified v1.9 and hash-pinned v1.8 rollback")
if __name__=="__main__":main()

