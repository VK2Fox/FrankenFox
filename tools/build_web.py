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
        extra_sources.extend([src/"site/static/js/codeplug/stock_baofeng.js",src/"site/static/js/flasher/c7000ui.js"])
        extra_sources.append(editor.parent/"files.js")
        original_extra={p:p.read_bytes() for p in extra_sources if p.exists()}
        original_editor=editor.read_bytes()
        original_flasher=flasher.read_bytes()
        reporting=src/"site/static/js/report.js"
        original_reporting=reporting.read_bytes()
        if importer.exists(): raise RuntimeError("Unexpected existing Pi-Star overlay")
        try:
            # Verified active continuation pages, retaining original zone references.
            def patch_exact(path, pairs):
                data=path.read_text(encoding="utf-8")
                for old,new in pairs:
                    if data.count(old)!=1: raise RuntimeError("Stock migration overlay anchor mismatch: "+old)
                    data=data.replace(old,new,1)
                path.write_text(data,encoding="utf-8")
            patch_exact(src/"site/static/js/codeplug/stock_baofeng.js",[
                ("// Channels past the first block's are in a layout not mapped yet (spec 5): only the first block's are read","// First block has a header; verified continuation pages contain 85 complete records."),
                ("const CH_PER_BLOCK = Math.floor((BLOCK_DATA - 0x10) / CH);","const CH_PER_BLOCK = Math.floor((BLOCK_DATA - 0x10) / CH);\nconst CH_CONT = Math.floor(BLOCK_DATA / CH);\n// Use only active pages, never stale/untagged pages. Preserve original 1-based indexes.\n// First three continuation blocks are confirmed by a real DM32 backup; later blocks remain unverified.\nfunction channelRecord(m, i) {\n const extra = i - CH_PER_BLOCK;\n if (extra >= CH_CONT * 3) return null;\n const p = m.get(extra < 0 ? BLK.channels : BLK.channels + 1 + Math.floor(extra / CH_CONT));\n const a = extra < 0 ? 0x10 + i * CH : (extra % CH_CONT) * CH;\n return p ? p.subarray(a, a + CH) : null;\n}"),
                ("const nCh = Math.min(out.channelCount, CH_PER_BLOCK);","const nCh = Math.min(out.channelCount, CH_PER_BLOCK + CH_CONT * 3);"),
                ("const c = readChannel(ch.subarray(0x10 + i * CH, 0x10 + (i + 1) * CH));\n\t\tif (c) out.channels.push","const record = channelRecord(m, i);\n\t\tconst c = record && readChannel(record);\n\t\tif (c && c.nameOk && c.rxHz && c.txHz) out.channels.push"),
                ("if (s.channelCount > CH_PER_BLOCK) note(\"too_many_channels\", s.channelCount - CH_PER_BLOCK);","if (s.channelCount > s.channels.length) note(\"too_many_channels\", s.channelCount - s.channels.length);"),
            ])
            patch_exact(src/"site/static/js/flasher/c7000ui.js",[("if (!conv || left()) return;\n\tif (!conv.counts.channels) {","if (!conv || left()) return;\n\tif (conv.notes.some(n => n.code === \"too_many_channels\")) {\n\t\tbox.append(notice(\"Incomplete stock channel conversion: no codeplug was automatically written. Open the original backup in Web CPS to review recoverable channels and zones before writing manually.\", \"warn\"));\n\t\treturn;\n\t}\n\tif (!conv.counts.channels) {")])
            # A full DM32 backup can contain both the original stock pages and a newer open-firmware image.
            # Preserve the EEPROM/flash mapping but omit calibration, settings journal and native bank region.
            patch_exact(editor.parent/"files.js",[
                ('const data = parts.get("c7000-data") || parts.get("c7000-data-start");', '''const data = parts.get("c7000-data") || parts.get("c7000-data-start");
		if (!spi && meta?.radio?.board === "dm32" && data?.data.length === 0x1000000) {
			const raw = data.data;
			const native = new Uint8Array(0x800000).fill(0xFF);
			native.set(raw.subarray(0x700000, 0x710000), 0);
			native.set(raw.subarray(0x720000, 0xF00000), 0x20000);
			const evidence = classify(native);
			if (evidence.layout === "openfw" && evidence.good > 0) {
				const useNative = meta?.firmware_now?.kind === "rfoundry" ||
					confirm("This backup contains a valid open-firmware codeplug. Open it instead of the original stock Baofeng records? Choose Cancel to use stock conversion.");
				if (useNative) return { kind: "image", image: imageFrom(native), board: "dm32" };
			}
		}'''),
            ])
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
            (editor.parent/"ff12-transfer.js").unlink(missing_ok=True)
            (editor.parent/"engineering.js").unlink(missing_ok=True)
        shutil.copy2(src/"LICENSE",engine/"UPSTREAM-LICENSE.txt")
        run(sys.executable,str(ROOT/"tools/customize_engine.py"),str(engine))
        assert "Auto import Pi-Star TGs" in (engine/"static/js/editor/engineering.js").read_text()
        assert "pistar-vk2fox.js?v=" in (engine/"static/js/editor/engineering.js").read_text()
        assert (engine/"static/js/editor/pistar-vk2fox.js").is_file()
        assert (engine/"static/js/editor/pistar-library.js").is_file()
        assert "Pi-Star Library" in (engine/"static/js/editor/engineering.js").read_text()
        assert "pistar-vk2fox.js" not in (engine/"static/js/editor/app.js").read_text()
        # Same relative asset base and IndexedDB origin as the public CPS.
        import re
        public_page=engine/"codeplug/index.html"
        page=public_page.read_text()
        private_page,n=re.subn(r'(/editor/)app\\.js(?=[?"\\\'])',r'\\1engineering.js',page)
        if n!=1:raise RuntimeError("CPS script tag marker mismatch")
        private_page=private_page.replace("VK2FOX Web CPS","VK2FOX Engineering CPS")
        (engine/"codeplug/engineering.html").write_text(private_page)
        assert (engine/"static/js/editor/ff12-transfer.js").is_file()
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
