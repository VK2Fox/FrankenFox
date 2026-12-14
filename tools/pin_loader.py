#!/usr/bin/env python3
"""Restrict the public loader to verified VK2FOX DM32 releases."""
import pathlib,sys
root=pathlib.Path(sys.argv[1])
p=root/"static/js/flasher/app.js"
s=p.read_text(encoding="utf-8")
def replace(old,new):
 global s
 if s.count(old)!=1: raise RuntimeError("Unexpected upstream loader source: "+old)
 s=s.replace(old,new,1)
replace("function startView() {", """let vkRelease = null;
let vkAccepted = null;
let vkCatalog = null;
async function vkFetch(url) {
 const controller=new AbortController();
 const timer=setTimeout(()=>controller.abort(),60000);
 try {
  const response=await fetch(url,{cache:"no-store",signal:controller.signal});
  if(!response.ok)throw Error("Request failed ("+response.status+"): "+url);
  return await response.arrayBuffer();
 } catch(e) { if(e.name==="AbortError")throw Error("Download timed out: "+url);throw e; }
 finally {clearTimeout(timer);}
}
async function vkReleases() {
 if(vkCatalog)return vkCatalog;
 const data=JSON.parse(new TextDecoder().decode(await vkFetch(new URL("../firmware/releases.json",location.href).href)));
 if(!Array.isArray(data.releases))throw Error("Invalid release catalogue");
 return vkCatalog=data.releases;
}
function startView() {
 const out=h("div",{class:"flasher"});
 out.append(panel("VK2FOX FrankenFox releases",notice("Back up firmware, calibration and codeplug before installation. Choose a release below; no firmware is installed automatically.","info"),h("p",{},"Loading releases…")));
 (async()=>{try{
 const releases=await vkReleases();if(!out.isConnected)return;
 const group="vk-firmware-release";
 let opened=null;
 const entries=releases.map(r=>{
 const title=h("summary",{style:"cursor:pointer;padding:10px 4px;font-weight:600"},r.tag+(r===releases[0]?" · Latest":"")+(r.installable?"":" · Unavailable"));
 const item=h("details",{class:"notice",name:group,style:"margin:8px 0;padding:4px 12px"},title,
 h("div",{style:"padding:4px 0 12px"},
 h("p",{},h("strong",{},r.stability)),
 h("p",{},r.description),
 h("p",{class:"small"},r.installable?("DM32 · "+r.bytes.toLocaleString()+" bytes · "+r.contacts+" contacts"):"Not available for web installation"),
 h("a",{href:r.url,target:"_blank",rel:"noopener"},"Release notes")," ",
 button("Select "+r.tag,()=>{vkRelease=r;vkAccepted=null;S.firmware=null;S.task="install";S.step=0;render()},{primary:true,disabled:!r.installable})));
 item.addEventListener("toggle",()=>{if(item.open){if(opened&&opened!==item)opened.open=false;opened=item}else if(opened===item)opened=null});
 return item;
 });
 out.replaceChildren(panel("Choose firmware release",h("p",{},"Select a version to expand its details, then choose Select to continue. No firmware is installed automatically."),...(entries.length?[entries[0]]:[]),
 ...(entries.length>1?[h("details",{class:"notice",style:"margin:12px 0"},h("summary",{style:"cursor:pointer;font-weight:600;padding:8px 0"},"Previous releases ("+(entries.length-1)+")"),...entries.slice(1))]:[]),
 h("p",{class:"small muted"},"Stability descriptions are based on release metadata and documented testing, not inferred from version numbers.")));
 }catch(e){if(out.isConnected)out.replaceChildren(notice(e.message,"bad"))}})();
 return out;
}
function upstreamStartViewUnused() {""")
replace("function buildView() {", """function buildView() {
 const out=h("div",{class:"flasher"});
 const forward=S.forward;
 forward(null);
 const progress=h("p",{role:"status"},"Checking selected release…");
 out.append(panel("Selected FrankenFox",progress));
 (async()=>{
  try{
   if(S.board?.id!=="dm32")throw Error("Only the DM32 board is supported");
   if(!vkRelease)throw Error("Return to the release list and select a firmware version.");
   const r=vkRelease;
   if(!r.installable||!/^(?:dm32-frankenfirmware-|FrankenFox-DM32-)v[0-9A-Za-z.\\-]+\\.bin$/.test(r.file))throw Error("Release is not installable");
   progress.textContent="Downloading "+r.tag+"…";
   const image=new Uint8Array(await vkFetch(new URL("../firmware/"+r.file,location.href).href));
   progress.textContent="Verifying firmware size and SHA-256…";
   if(image.length!==r.bytes||image.length>901120||await sha256(image)!==r.sha256)throw Error("Firmware size or SHA-256 mismatch");
   progress.textContent="Checking DM32 manifest and compatibility…";
   const manifest=await forDevBuild(S.board,image);
   manifest.version=r.tag;manifest.git=r.source_commit;
   const board=await verify(manifest,image,fb(),"dm32");
   if(!out.isConnected)return;
   S.firmware={manifest,image,source:"VK2FOX FrankenFox "+r.tag,origin:"own",board};
   out.replaceChildren(panel("Selected firmware",notice("Verified "+r.tag+" — "+r.bytes.toLocaleString()+" bytes.","ok"),h("p",{},r.stability+": "+r.description),h("p",{},"Continue to the original device checks and backup procedure.")));
   const agree=h("input",{type:"checkbox",checked:false});
   const proceed=button("Continue",()=>{if(!agree.checked)return;vkAccepted=r.tag+":"+r.sha256;next()},{primary:true,disabled:true});
   agree.addEventListener("change",()=>{proceed.disabled=!agree.checked;if(!agree.checked)vkAccepted=null});
   out.append(panel("USE AT OWN RISK",notice("Experimental firmware can render the radio unusable or erase settings, contacts, calibration or other data. Hardware validation is incomplete. Verify your recovery method and retain a complete backup before proceeding.","warn"),h("label",{},agree," I understand the risks, have backed up my radio and accept responsibility for installing this release.")));
   forward(proceed);
  }catch(e){if(out.isConnected){out.replaceChildren(notice(e.message,"bad"));forward(null)}}
 })();
 return out;
}
function upstreamBuildViewUnused() {""")
replace("function writeView() {", """function writeView() {
 if(!S.sim && (!vkRelease || vkAccepted!==vkRelease.tag+":"+vkRelease.sha256 || !S.firmware || S.firmware.manifest.version!==vkRelease.tag)){
  S.forward(null);return panel("Risk acknowledgement required",notice("Return to release selection and verify the selected image and acknowledge the risks before installing.","bad"));
 }
""")
replace("S.data = await loadData();", """S.data = await loadData();
  S.data.radios=S.data.radios.filter(r=>r.flash.board==="dm32");
  if(S.data.radios.length!==1)throw Error("DM32 board registry unavailable");""")
replace('if (/(?:^#|&)update(?:&|$)/.test(location.hash)) {','if (false) {')
replace("showBetaNotice();","/* Upstream release promotion omitted for VK2FOX builds. */")
# The stock radio does not expose RadioFoundry DebugLink. Keep upstream
# stock/open-firmware detection and bootloader checks, but make the distinction explicit.
replace("await bundledFor(null);", "/* VK2FOX uses its verified release catalogue, not upstream bundled builds. */")
replace("const link = await connectSerial();\n\t\t\tconst p = await probe(link);\n\t\t\tif (!p) throw await noAnswer(link);\n\t\t\tconst r = S.data.radios.find", """const link = await connectSerial(true, status);
			const p = await probe(link);
			if (!p) throw await noAnswer(link);
			const r = S.data.radios.find""")
replace("async function connectSerial() {", "async function connectSerial(manual = false, status = null) {")
replace("stream = granted.length ? await SerialStream.open(granted[0]) : await SerialStream.request();", """if (manual) {
			if(status)status.replaceChildren(h("p",{},"Select the programming cable. This tests custom firmware DebugLink only."));
			const port = await serialApi().requestPort({filters: []});
			if(status)status.replaceChildren(h("p",{},"Cable selected. Opening serial port and checking for compatible custom firmware…"));
			stream = await SerialStream.open(port);
		} else {
			stream = granted.length ? await SerialStream.open(granted[0]) : await SerialStream.request();
		}""")
replace("const detect = button(t(\"flash.radio.detect\"), async () => {", "const detect = button(\"Detect compatible custom firmware (manual COM port)\", async () => {")
replace("return panel(t(\"flash.radio.title\"), list,", """return panel(t("flash.radio.title"),
		notice("Original Baofeng firmware or another firmware without DebugLink: select the DM32 model below manually. Do not use Detect custom firmware for factory or bootloader mode. The next steps ask which firmware is installed and retain the original hardware, backup and bootloader checks.","info"), list,""")
replace("out.replaceChildren(panel(t(\"flash.now.title\"), opts, detail, status));", """out.replaceChildren(panel(t("flash.now.title"),
			notice("Choose Original firmware for factory Baofeng, RadioFoundry for a compatible DebugLink installation, or Another open firmware / Unknown for migration. Compatibility must be established before writing; unknown firmware is not automatically supported.","info"),
			opts, detail, status));""")

p.write_text(s,encoding="utf-8")
