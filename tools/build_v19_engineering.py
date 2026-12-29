#!/usr/bin/env python3
"""Build an isolated v1.9.1 fox-hunt bench image; never overwrite a released version."""
import pathlib, json, re, hashlib, shutil, os
from build_multimode_firmware import ROOT, prepare, run, output
tree=prepare(ROOT/"build/v19-engineering-source")
p=tree/"core/aprs/aprs.c"
s=p.read_text()
old="c->region = APRS_REGION_NA;"
if s.count(old)!=1: raise RuntimeError("APRS default marker changed")
p.write_text(s.replace(old,"c->region = APRS_REGION_AU;",1))
# The upstream host fixture assumes the North American factory default.
# Change only the default-region assertion and its simulated RF frequency.
# Keep the independent corrupted-settings fallback test unchanged.
t=tree/"tests/host/aprsRadioTest.c"
s=t.read_text()
for old,new in (("144390000u","145175000u"),("!c.tx_on && c.region == APRS_REGION_NA && aprs_cfg_freq(&c) == APRS_HZ","!c.tx_on && c.region == APRS_REGION_AU && aprs_cfg_freq(&c) == APRS_HZ")):
 if s.count(old)!=1: raise RuntimeError("APRS test fixture marker changed: "+old)
 s=s.replace(old,new,1)
t.write_text(s)

from prepare_v19_spectrum import apply
apply(tree)
run("patch","--batch","--forward","--fuzz=0","-p1","-i",ROOT/"firmware/signals/v19-encoder.patch",cwd=tree)
run("patch","--batch","--forward","--fuzz=0","-p1","-i",ROOT/"firmware/signals/v191.patch",cwd=tree)
# Build host regressions on the patched corresponding source before compiling the radio.
run("make","-C",tree/"tests/host","-j2","uiSignalToolsTest","radioListenBandsTestMonitor","cpsTest")
run("./uiSignalToolsTest",cwd=tree/"tests/host")
run("./radioListenBandsTestMonitor",cwd=tree/"tests/host")
run("./cpsTest",cwd=tree/"tests/host")
(tree/"build").mkdir(exist_ok=True)
run("cc","-std=c11","-Wall","-Wextra","-Werror","-Icore","-Ihal","tests/host/ffEncoderBankTest.c","-o","build/ffEncoderBankTest",cwd=tree)
run("./build/ffEncoderBankTest",cwd=tree)

run("python3",ROOT/"tests/test_v191.py",tree)
flags=["RFOUNDRY_RELEASE=v1.9.1"]+["CONFIG_"+x+"=y" for x in ("P25","P25_TRUNK","NXDN","YSF","M17","DSTAR","APRS","APRS_AFSK","APRS_DMR","APRS_RX","APRS_IGATE","GPS","MDC1200","RSSI_GRAPH","MONITOR_SCAN")]
flags+=["CONFIG_"+x+"=n" for x in ("NET_HTTP","SFR","SATELLITE_TLE","CW","AIR_RAW")]
tool=tree/"tools/docker/csky-toolchain/run.sh"
run(tool,"make","-j2","BOARD=dm32",*flags,"all","stack-check",cwd=tree)
run(tool,"make","BOARD=dm32",*flags,"size",cwd=tree)
resolved=output(tool,"make","-s","BOARD=dm32",*flags,"print-config",cwd=tree)
features=dict(re.findall(r"(?m)^([A-Z][A-Z0-9_]+)=(y|n)$",resolved))
for x in ("APRS","APRS_AFSK","APRS_DMR","APRS_RX","APRS_IGATE","GPS","P25","NXDN","YSF","M17","DSTAR","RSSI_GRAPH","MONITOR_SCAN"):
 if features.get(x)!="y": raise RuntimeError("Missing "+x)
out=ROOT/"build/v19-engineering";out.mkdir(parents=True,exist_ok=True)
data=(tree/"build/dm32/rfoundry_dm32.bin").read_bytes()
if not 0<len(data)<=901120:raise RuntimeError("Invalid application size")
name="FrankenFox-DM32-v1.9.1-engineering.bin"
(out/name).write_bytes(data)
(out/"resolved-features.json").write_text(json.dumps(features,indent=2))
(out/"manifest.json").write_text(json.dumps({"version":"v1.9.1-engineering","board":"dm32","source_commit":os.environ.get("GITHUB_SHA"),"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"codec_included":False,"hardware_tested":False,"installable":False,"release_eligible":False,"bench_test_only":True,"default_aprs_region":"AU","n2ugs_map_integrated":False,"signal_tools":["RSSI_GRAPH","MONITOR_SCAN","FOX_HUNT","FOX_HUNT_HISTORY","FOX_HUNT_REFERENCE","RSSI_SPECTRUM_SWEEP"],"fox_hunt":{"rx_only":True,"rated_vhf_uhf_only":True,"attenuation":"experimental-lna-off-uncalibrated","history_samples":60,"nominal_sample_ms":100,"relative_reference":True},"spectrum":{"bins":21,"spans_hz":[250000,500000,1000000],"rx_only":True,"calibrated":False},"rotary_encoder":{"protocol":1,"default":"channel","modes":["channel","auto","talkgroup"],"supported":["DMR","NXDN","P25"],"memory_conventional_only":True},"pocsag_rf_integrated":False,"ff12_protocol":2,"legacy_channels":1024,"legacy_contacts":1024,"contact_bank_capacity":10000,"talkgroup_bank_capacity":10000},indent=2))
shutil.copy2(tree/"LICENSE",out/"RADIOFOUNDRY-LICENSE.txt")
shutil.copy2(ROOT/"upstream/dm32-nxdn-p25/LICENSE",out/"DONOR-GPL-3.0.txt")
run("git","-C",tree,"diff","--check")
run("tar","--exclude=.git","--exclude=build","--exclude=tests/host/cpsTest","--exclude=tests/host/uiSignalToolsTest","--exclude=tests/host/radioListenBandsTestMonitor","--exclude=tests/host/out","-czf",out/"prepared-source.tar.gz","-C",tree,".")

