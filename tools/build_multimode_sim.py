#!/usr/bin/env python3
"""Compile the release's prepared C UI, not the previous simulator fork."""
import pathlib,sys,subprocess,json,shutil
root=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
here=pathlib.Path(__file__).resolve().parents[1];host=root/"tests/host"
features=json.loads(pathlib.Path(sys.argv[3]).read_text())
# Host HAL stubs must remain host-specific. UI feature toggles reflect the MCU.
names=("FM","DMR","DMR_TRUNK","P25","P25_TRUNK","NXDN","YSF","M17","DSTAR","UI_COLOR","UI_KAWAII","FONT_AA","FONT_BIG","RSSI_GRAPH","MDC1200","APRS","GPS","SCAN","DUAL_WATCH","SATELLITE_TLE","MONITOR_SCAN","CW","AUTO_DIGITAL","SFR","HOTSPOT","HOTSPOT_M17","NET_HTTP","NXDN_SCRAMBLER","P25_DES","SIG_TONES","DSTAR_TX_EQ")
flags=" ".join("-DCONFIG_"+k+"="+str(int(features[k]=="y")) for k in names if k in features)
# Browser sample settings must select the same modern default as the firmware.
p=host/"sim/ui_sim.c"
s=p.read_text(); start=s.index("void sim_reset("); end=s.index("ui_app_init();",start)
s=s[:end]+"""\n#if CONFIG_UI_KAWAII
    ui_svc_setting_set(UI_SET_CLASSIC_STYLE, UI_STYLE_RADIOFOUNDRY);
#endif
    ui_svc_setting_set(UI_SET_THEME, 0);
    ui_svc_setting_set(UI_SET_ACCENT, 0);
    """+s[end:]
p.write_text(s)
shutil.copy2(here/"simulator/wasm_bridge.c",host/"vk_browser.c")
mk=host/"vk-browser.mk"
mk.write_text("""include Makefile
vk-browser: vk_browser.c $(UIDEPS) $(CJK)
\temcc $(UIFLAGS) """+flags+""" -O1 vk_browser.c $(UIAPP) $(CJK) $(CORE)/dstar/dstar_codeplug.c $(CORE)/aprs/aprs_fmt.c -sUSE_ZLIB=1 -sMODULARIZE=1 -sEXPORT_ES6=1 -sENVIRONMENT=web -sALLOW_MEMORY_GROWTH=1 -sNO_EXIT_RUNTIME=1 -sEXPORTED_FUNCTIONS='["_vk_reset","_vk_key","_vk_error","_vk_frame"]' -sEXPORTED_RUNTIME_METHODS='["ccall","UTF8ToString"]' -o $(VK_OUT)/radio-ui.mjs
""")
subprocess.run(["make","-f",str(mk),"vk-browser","VK_OUT="+str(out)],cwd=host,check=True)
for n in ("radio-ui.mjs","radio-ui.wasm"):
 if not 0<(out/n).stat().st_size<25*1024*1024:raise RuntimeError("Invalid browser asset")
shutil.copy2(root/"LICENSE",out/"LICENSE.txt")
shutil.copy2(here/"upstream/dm32-nxdn-p25/LICENSE",out/"DONOR-GPL-3.0.txt")
(out/"release.json").write_text(json.dumps({"version":"v1.2.1","source_commit":sys.argv[4],"features":features}))
