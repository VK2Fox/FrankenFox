#!/usr/bin/env python3
"""Build a relocatable VK2FOX web suite from pinned RadioWorks v1.3.0."""
import argparse, pathlib, shutil, subprocess, sys, json, zipfile, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
PIN="96b30a7ae0f38becede05a7c49ab7b006d2ed082"
def run(*args,**kw): return subprocess.run(args,check=True,**kw)
def build(out):
    out=out.resolve()
    if out.exists(): raise SystemExit("Output already exists; choose a new path")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged=pathlib.Path(tmp)/"frankenfirmware"
        staged.mkdir()
        src=ROOT/"upstream/radioworks-web"
        actual=subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()
        if actual!=PIN: raise RuntimeError("RadioWorks engine pin mismatch")
        engine=staged/"engine"
        # Apply JS overlays before upstream stamps all module URLs. Restore source afterwards.
        editor=src/"site/static/js/editor/app.js"
        flasher=src/"site/static/js/flasher/app.js"
        importer=editor.parent/"pistar-vk2fox.js"
        extra_sources=[editor.parent.parent/"codeplug/model.js",editor.parent/"kpg.js",editor.parent/"columns.js"]
        original_extra={p:p.read_bytes() for p in extra_sources if p.exists()}
        original_editor=editor.read_bytes()
        original_flasher=flasher.read_bytes()
        reporting=src/"site/static/js/report.js"
        original_reporting=reporting.read_bytes()
        if importer.exists(): raise RuntimeError("Unexpected existing Pi-Star overlay")
        try:
            run(sys.executable,str(ROOT/"tools/pin_loader.py"),str(src/"site"))
            run(sys.executable,str(ROOT/"tools/install_pistar_import.py"),str(src/"site"))
            run(sys.executable,str(ROOT/"tools/redirect_reporting.py"),str(src/"site"))
            run(sys.executable,str(src/"site/build.py"),"--out",str(engine),"--repo-url","https://github.com/w2wfp/radioworks","--ref","v1.3.0",cwd=src)
        finally:
            for p,data in original_extra.items():p.write_bytes(data)
            editor.write_bytes(original_editor)
            flasher.write_bytes(original_flasher)
            reporting.write_bytes(original_reporting)
            importer.unlink(missing_ok=True)
            (editor.parent/"pistar-library.js").unlink(missing_ok=True)
        shutil.copy2(src/"LICENSE",engine/"UPSTREAM-LICENSE.txt")
        run(sys.executable,str(ROOT/"tools/customize_engine.py"),str(engine))
        assert "Auto import Pi-Star TGs" in (engine/"static/js/editor/app.js").read_text()
        assert "pistar-vk2fox.js?v=" in (engine/"static/js/editor/app.js").read_text()
        assert (engine/"static/js/editor/pistar-vk2fox.js").is_file()
        assert (engine/"static/js/editor/pistar-library.js").is_file()
        assert "Pi-Star Library" in (engine/"static/js/editor/app.js").read_text()
        site_json=engine/"data/site.json"
        site_data=json.loads(site_json.read_text())
        site_data.pop("reports",None)
        site_data["repo"]="https://github.com/VK2Fox/FrankenFox"
        site_data.pop("community",None)
        site_json.write_text(json.dumps(site_data))
        assert "api.radiofoundry.org" not in (engine/"static/js/flasher/app.js").read_text()
        assert "https://github.com/VK2Fox/FrankenFox/issues/new" in (engine/"static/js/report.js").read_text()
        run(sys.executable,str(ROOT/"tools/build_release_catalog.py"),str(engine/"firmware"))
        # The upstream flasher reads this optional bundle index even for published releases.
        # Preserve a generated index if present; do not fabricate firmware metadata.
        bundle=engine/"firmware/bundled.json"
        if not bundle.is_file():
            print("WARNING: upstream bundled.json not generated; inspect loader bundle fallback")
        shutil.copytree(ROOT/"web-cps",staged/"directory",ignore=shutil.ignore_patterns("README.md","cps.html","cps.js"))
        shutil.copy2(ROOT/"web-suite/index.html",staged/"index.html")
        for name in ("simulator.html","simulator.css","simulator.js","simulator-model.js","radio-ui.html","radio-ui.js","startup-image.html","startup-image.js","startup-image-model.js","frankenfox.svg","multimode.html","multimode.js","multimode-model.js"):
            shutil.copy2(ROOT/"web-suite"/name,staged/name)
        run(sys.executable,str(ROOT/"tools/fetch_radio_ui.py"),str(staged/"radio-ui"))
        # Stamp the page with the actual verified simulator source, not a fixed version.
        release=staged/"radio-ui/release.json"
        if not release.is_file(): raise RuntimeError("Matching simulator package missing")
        info=json.loads(release.read_text())
        page=staged/"radio-ui.html"
        page.write_text(page.read_text().replace("BUILD_SOURCE",info["source_commit"]))
        print("Installed simulator",info["version"],info["source_commit"])
        # Old prototype URLs redirect to the current native simulator, not invented features.
        (staged/"simulator.html").write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=radio-ui.html"><a href="radio-ui.html">Current firmware simulator</a>')
        shutil.copy2(ROOT/"web-suite/style.css",staged/"style.css")
        shutil.copy2(ROOT/"web-flasher/index.html",staged/"flash.html")
        for name in ("cps.html","cps.js"):
            shutil.copy2(ROOT/"web-cps"/name,staged/name)
        shutil.copy2(ROOT/"web-flasher/loader.js",staged/"loader.js")
        shutil.copy2(ROOT/"web-suite/hamhub-theme.css",staged/"hamhub-theme.css")
        (staged/"engine-info.json").write_text(json.dumps({"engine":"RadioWorks v1.3.0 with VK2FOX interface","frankenfirmware_write_supported":False,"firmware_release_included":True},indent=2))
        run(sys.executable,str(ROOT/"tools/brand_public_links.py"),str(staged))
        # Only verified published firmware images are staged; no private dumps.
        for p in staged.rglob("*"):
            if p.is_file() and p.stat().st_size>25*1024*1024: raise RuntimeError("Cloudflare asset too large: "+str(p))
        staged.rename(out)
    print("Built",out)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=pathlib.Path,default=ROOT/"build/web/frankenfirmware")
    p.add_argument("--zip",type=pathlib.Path)
    a=p.parse_args();build(a.out)
    if a.zip:
        a.zip.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(a.zip,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(a.out.rglob("*")):
                if f.is_file(): z.write(f,"frankenfirmware/"+f.relative_to(a.out).as_posix())
if __name__=="__main__": main()
