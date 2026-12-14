#!/usr/bin/env python3
"""Prepare the pinned DM32 multimode fork for Frankenfirmware engineering builds.
No radio access, proprietary codec, or automatic publishing.
"""
import argparse, pathlib, subprocess, sys, importlib.util, json, shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]
DONOR=ROOT/"upstream/dm32-nxdn-p25"
PIN="6a459d9fea89c59ff84e064fd142c69daab5c3d9"
BASE="e89121e97a314f0ddd0475f848713ba10710d7db"
def run(*a,**kw):subprocess.run(list(map(str,a)),check=True,**kw)
def output(*a,**kw):return subprocess.check_output(list(map(str,a)),text=True,**kw).strip()
def prepare(tree):
 if output("git","-C",DONOR,"rev-parse","HEAD")!=PIN:raise RuntimeError("Donor pin mismatch")
 spec=importlib.util.spec_from_file_location("donor_build",DONOR/"tools/build_current.py")
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 if mod.PIN!=BASE:raise RuntimeError("Unexpected RadioFoundry base")
 mod.prepare(tree,dstar=True)
 # Donor explicitly exposes an uncalibrated manual FM bench band. Keep its internal
 # enum and checks, but make the band receive-only so the common TX band gate refuses it.
 p=tree/"boards/dm32/board.c";s=p.read_text()
 old="[BENCH_TX_BAND] = { 220000000, 230000000, true }"
 if s.count(old)!=1:raise RuntimeError("Bench TX band marker changed; review before building")
 p.write_text(s.replace(old,"[BENCH_TX_BAND] = { 220000000, 230000000, false }"))
 # Strict shared UI overlay; abort rather than silently dropping a failed patch.
 run(sys.executable,ROOT/"tools/prepare_multimode_brand.py",tree)
 # v1.1: expose the existing native DMR dial explicitly in the Talk to menu.
 p=tree/"core/ui/ui_menus.c";u=p.read_text()
 old='TR(PICKER_ROW_DIAL_NUMBER, "Dial a number...")'
 if u.count(old)!=1:raise RuntimeError("Native DMR dial marker changed")
 u=u.replace(old,'"Manual talkgroup / ID"',1)
 p.write_text(u)

 run(sys.executable,ROOT/"tools/prepare_v12_banks.py",tree)
 run(sys.executable,ROOT/"tools/prepare_v13_menu.py",tree)
 return tree
PROFILES={
 "full": {"P25","NXDN","YSF","M17","DSTAR"},
 "dmr-fm":set(),
 "digital-voice":{"P25","YSF","M17","DSTAR"},
 "commercial":{"P25","NXDN"},
 "fusion":{"P25","YSF"},
}
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument("--tree",type=pathlib.Path,default=ROOT/"build/multimode-source")
 ap.add_argument("--profile",choices=PROFILES,default="full")
 ap.add_argument("--prepare-only",action="store_true")
 args=ap.parse_args();tree=prepare(args.tree.resolve())
 modes=PROFILES[args.profile]
 flags=["CONFIG_"+m+"="+("y" if m in modes else "n") for m in ("P25","NXDN","YSF","M17","DSTAR")]
 # P25 trunk follows P25; these optional services are omitted to fit the board RAM.
 flags+=["CONFIG_P25_TRUNK="+("y" if "P25" in modes else "n"),"CONFIG_NET_HTTP=n","CONFIG_SFR=n","CONFIG_SATELLITE_TLE=n","CONFIG_MONITOR_SCAN=n","CONFIG_CW=n","CONFIG_AIR_RAW=n","CONFIG_MDC1200=y"]
 out=ROOT/"build/multimode-engineering"/args.profile;out.mkdir(parents=True,exist_ok=True)
 (out/"build-profile.json").write_text(json.dumps({"profile":args.profile,"requested_modes":["FM","DMR",*sorted(modes)],"flags":flags,"donor_commit":PIN,"radiofoundry_commit":BASE,"hardware_tested":False,"expanded_contacts_integrated":True,"expanded_bank_transport":"DF4/1","expanded_menu_integrated":False,"installable":False},indent=2)+"\n")
 if args.prepare_only:return
 run(tree/"tools/docker/csky-toolchain/run.sh","make","-j2","BOARD=dm32",*flags,"all","stack-check",cwd=tree)
 run(tree/"tools/docker/csky-toolchain/run.sh","make","BOARD=dm32",*flags,"size",cwd=tree)
 img=tree/"build/dm32/rfoundry_dm32.bin"
 if not 0<img.stat().st_size<=901120:raise RuntimeError("Application size outside slot")
 shutil.copy2(img,out/"dm32-multimode-engineering.bin")
 # Resolve feature flags from the exact MCU configuration rather than guessing simulator capabilities.
 config=output(tree/"tools/docker/csky-toolchain/run.sh","make","-s","BOARD=dm32",*flags,"print-config",cwd=tree)
 import re
 features=dict(re.findall(r"(?m)^([A-Z][A-Z0-9_]+)=(y|n)$",config))
 if not all(features.get(x)=="y" for x in ("FM","DMR",*modes)):raise RuntimeError("Resolved feature mismatch")
 (out/"resolved-features.json").write_text(json.dumps(features,indent=2))
 # Retain the exact prepared corresponding source, including untracked source from the patches.
 run("git","-C",tree,"diff","--check")
 run("git","-C",tree,"diff","--binary",stdout=(out/"prepared.patch").open("wb"))
 shutil.copy2(DONOR/"LICENSE",out/"DONOR-GPL-3.0.txt")
 shutil.copy2(tree/"LICENSE",out/"RADIOFOUNDRY-LICENSE.txt")
 # Full source snapshot; no git data or binary/build outputs.
 run("tar","--exclude=.git","--exclude=build","-czf",out/"prepared-source.tar.gz","-C",tree,".")
if __name__=="__main__":main()
