import pathlib,sys,shutil
root=pathlib.Path(sys.argv[1])
p=root/"static/js/editor/app.js"
s=p.read_text(encoding="utf-8")
marker='import { openRrImport } from "./rrpart.js";'
assert s.count(marker)==1
s=s.replace(marker,marker+'\nimport { openPiStar, openLibrary, openExpanded, mergeMain, mergedTalkgroups, recoverLegacyWorkspace } from "./pistar-vk2fox.js";')
marker='button(t("editor.w2c.import_tg"), () => openRrImport(api()), { quiet: true })) : null;'
assert s.count(marker)==1
s=s.replace(marker,'button(t("editor.w2c.import_tg"), () => openRrImport(api()), { quiet: true }), button("Auto import Pi-Star TGs", () => openLibrary(api()), { primary: true }), button("Add TGs to radio codeplug", () => openPiStar(api()))) : null;')
marker='button(t("editor.undo"), undo, { disabled: !S.history.canUndo, quiet: true }),'
assert s.count(marker)==1
s=s.replace(marker,'button("Pi-Star Library", () => openLibrary(api()), { primary: true }), button("Separate TG bank", () => openExpanded(api())), button("Move expanded TGs out of codeplug", () => recoverLegacyWorkspace(api())), button("Save expanded project", () => saveExpandedProject()),\n\t\t\t'+marker)
merge_js="\nasync function mergeChannelZones(file) {\n try {\n  if(file.size>2000000)throw Error(\"Merge file too large\");\n  const d=JSON.parse(await file.text());\n  if(d.format!==\"frankenfox-channel-zone-merge/1\"||!Array.isArray(d.channels)||!Array.isArray(d.zones)||d.channels.length>1024||d.zones.length>LIMITS.zones)throw Error(\"Invalid merge package\");\n  const m=S.model, byNo=new Map(m.channels.map(c=>[c.number,c])), added=[], updates=[], seen=new Set(), conflicts=new Set(), reports=[];\n  if(!m.channels.length)throw Error(\"Read or open your current codeplug first\");\n  for(const c of d.channels){\n   if(!Number.isInteger(c.number)||c.number<1||c.number>1024||seen.has(c.number)||typeof c.name!==\"string\"||!c.name||c.name.length>16||![\"fm\",\"dmr\"].includes(c.mode)||![c.rxHz,c.txHz].every(n=>Number.isInteger(n)&&n>0&&n<1e9))throw Error(\"Invalid channel record\");\n   seen.add(c.number);\n   const old=byNo.get(c.number);\n   if(old){\n    if(old.name!==c.name||old.rxHz!==c.rxHz||old.txHz!==c.txHz||old.mode!==c.mode){conflicts.add(c.number); reports.push(\"Slot \"+c.number+\": retained \"+old.name+\" instead of \"+c.name); }\n    continue;\n   }\n   if(c.number===6){conflicts.add(c.number);reports.push(\"Protected slot 6 is vacant; not changed\");continue;}\n   if(![3,6,9].includes(c.power)||![12.5,25].includes(c.bw)||![1,2].includes(c.timeslot)||!Number.isInteger(c.colorCode)||c.colorCode<0||c.colorCode>15||typeof c.rxOnly!==\"boolean\"||![c.rxTone,c.txTone].every(t=>typeof t===\"string\"&&/^(?:[0-9]{2,3}\\.[0-9])?$/.test(t)))throw Error(\"Invalid settings for slot \"+c.number);\n   const resolve=(rows,name)=>{if(name===\"None\"||!name)return null;const a=rows.filter(r=>r.name===name);if(a.length!==1)throw Error(\"Missing or ambiguous reference \"+name+\" for channel \"+c.number);return a[0];};\n   const contact=c.mode===\"dmr\"?resolve(m.contacts,c.contactName):null;\n   if(c.mode===\"dmr\"&&!contact)throw Error(\"Missing digital TX contact for \"+c.name);\n   const rxList=c.mode===\"dmr\"?resolve(m.rxLists,c.rxListName):null;\n   const row=newChannel({number:c.number,name:c.name,rxHz:c.rxHz,txHz:c.txHz,mode:c.mode,power:c.power,bw:c.bw,rxOnly:c.rxOnly,rxTone:c.mode===\"fm\"?c.rxTone:\"\",txTone:c.mode===\"fm\"?c.txTone:\"\",colorCode:c.colorCode,timeslot:c.timeslot,contact,rxList,dmrId:0});\n   added.push(row);byNo.set(c.number,row);\n  }\n  if(m.channels.length+added.length>1024)throw Error(\"Channel capacity exceeded\");\n  const zoneNames=new Set();\n  for(const z of d.zones){\n   if(typeof z.name!==\"string\"||!z.name||z.name.length>16||zoneNames.has(z.name)||!Array.isArray(z.members)||z.members.length>LIMITS.zoneChannels||!z.members.every(n=>seen.has(n)))throw Error(\"Invalid zone relationship\");\n   zoneNames.add(z.name);\n   const matches=m.zones.filter(x=>x.name===z.name||(z.name===\"GENERAL\"&&x.name===\"GENRAL\"));\n   if(matches.length>1)throw Error(\"Ambiguous zone \"+z.name);\n   const old=matches[0], members=[];\n   for(const n of z.members){const c=byNo.get(n);if(!c||(conflicts.has(n)&&!(old?.channels||[]).includes(c))){reports.push(\"Zone \"+z.name+\": skipped unresolved slot \"+n);continue;}if(!members.includes(c))members.push(c);}\n   const combined=[...members,...(old?.channels||[]).filter(c=>!members.includes(c))];\n   if(combined.length>LIMITS.zoneChannels||combined.some(c=>!c||typeof c!==\"object\"))throw Error(\"Invalid existing members or zone capacity: \"+z.name);\n   updates.push({old,name:z.name,channels:combined});\n  }\n  if(m.zones.length+updates.filter(z=>!z.old).length>LIMITS.zones)throw Error(\"Zone capacity exceeded\");\n  const summary=\"Add \"+added.length+\" channels; retain \"+m.channels.length+\" existing channels; update \"+updates.length+\" zones; \"+conflicts.size+\" occupied/protected slot conflicts. Existing radio ID, contacts and channel 6 remain unchanged. New digital channels use existing radio ID. No radio write occurs. Review Problems before writing.\";\n  const report=reports.length?\"\\n\\nConflicts / skipped memberships:\\n\"+reports.join(\"\\n\"):\"\";\n  if(!window.confirm(summary+report))return;\n  change(\"Merge channels and zones\",()=>{m.channels.push(...added);for(const z of updates){if(z.old)z.old.channels=z.channels;else m.zones.push({name:z.name,channels:z.channels,slot:null});}});\n  say(summary+report,reports.length?\"warn\":\"ok\");\n } catch(e){say(\"Merge refused: \"+e.message,\"bad\");}\n}\n"
marker='function renderToolbar(errors) {'
assert s.count(marker)==1
s=s.replace(marker,merge_js+'\n'+marker)
marker='toolbar.replaceChildren(\n\t\th("div", { class: "ed-group" },'
assert s.count(marker)==1
s=s.replace(marker,'const mergeInput = h("input", { type: "file", accept: ".json", hidden: true, onchange: async () => { const f=mergeInput.files?.[0]; mergeInput.value=""; if(f) await mergeChannelZones(f); } });\n\t'+marker)
marker='button(t("editor.open"), () => input.click()), input,'
assert s.count(marker)==1
s=s.replace(marker,marker+' button("Merge channels / zones", () => mergeInput.click()), mergeInput,')
# Main model overlay. Never encode expanded records with the legacy binary encoder.
def patch(old,new):
 global s
 if s.count(old)!=1: raise RuntimeError("Upstream marker mismatch: "+old)
 s=s.replace(old,new,1)
patch('function saveFile(kind) {','''function saveFile(kind) {
 if (expandedActive()) return say("Expanded codeplug: legacy binary export blocked. Use Save expanded project.", "bad");''')
patch('function writeRadio() {','''function writeRadio() {
 if (expandedActive()) return say("Expanded codeplug requires matching firmware and transfer protocol. Radio write blocked.", "bad");''')
patch('function draftSoon() {','''function expandedActive(){return S.model.contacts.length>1024 || S.model.contacts.some(c=>c.number>1024);}
function expandedDraft(){
 const m=S.model; numberAll(m); const extra=m.contacts.filter(c=>c.number>1024);
 if(!expandedActive())return {bytes:saveBytes(encode(m)),extra:[]};
 if(m.contacts.some(c=>!Number.isInteger(c.number)||c.number<1||c.number>20000))throw Error("Invalid expanded slot");
 const keep=m.contacts.filter(c=>c.number<=1024),removed=new Set(extra);
 if([...m.channels,...(m.vfo||[])].some(c=>c&&(removed.has(c.contact)||Number(c.contact?.number??c.contact)>1024))||m.rxLists.some(l=>l.contacts.some(c=>(removed.has(c)||Number(c?.number??c)>1024))))throw Error("Expanded references not supported");
 if(extra.some(c=>c.trunk||c.folder||c.zone||c.type!=="group"))throw Error("Expanded folder/system/private records cannot yet be saved in the project format");
 return {bytes:saveBytes(encode({...m,contacts:keep})),extra:extra.map(c=>({number:c.number,id:c.id,name:c.name,mode:c.mode??"any",type:c.type,timeslot:c.timeslot}))};
}
function saveExpandedProject(){
 try {const d=expandedDraft();download("frankenfirmware-project.json",new TextEncoder().encode(JSON.stringify({format:"vk2fox-project/1",base:Array.from(d.bytes),extra:d.extra})));}catch(e){say(e.message,"bad")}
}
function draftSoon() {''')
patch('bytes: saveBytes(encode(S.model)), name: S.fileName','...expandedDraft(), name: S.fileName')
patch('load(decode(imageFrom(draft.bytes)), draft.name || "codeplug");','const restored=decode(imageFrom(draft.bytes)); if(Array.isArray(draft.extra)) restored.contacts.push(...draft.extra); load(restored, draft.name || "codeplug");')
patch('async function openPicked(name, bytes) {','''async function openPicked(name, bytes) {
 if(name.endsWith(".json")){
  try{
   const d=JSON.parse(new TextDecoder().decode(bytes));
   if(d.format!=="vk2fox-project/1"||!Array.isArray(d.base)||!Array.isArray(d.extra)||d.extra.length>18976||!d.extra.every(c=>Number.isInteger(c.number)&&c.number>1024&&c.number<=20000&&Number.isInteger(c.id)&&c.id>0&&c.id<=16777215&&["dmr","p25","nxdn","any"].includes(c.mode)&&c.type==="group"&&typeof c.name==="string"&&c.name.length<=16)||new Set(d.extra.map(c=>c.number)).size!==d.extra.length)throw Error("Invalid expanded project");
   const model=decode(imageFrom(Uint8Array.from(d.base)));model.contacts.push(...d.extra);load(model,name);show("talkgroups");return;
  }catch(e){return say("Project open failed: "+e.message,"bad")}
 }
''')
# Extend file picker without modifying legacy transport.
s=s.replace('accept: ".bin,.zip,.yaml,.yml,.csv,.txt"','accept: ".bin,.zip,.yaml,.yml,.csv,.txt,.json"')
patch('encode: () => encode(S.model),','encode: () => { if(expandedActive())throw Error("Use Save expanded project; legacy export cannot preserve expanded records."); return encode(S.model); },')
patch('function api() {','''async function ffWriteBank(rows) {
 return exclusive(async()=>{
  try{
   const c=await connect();if(!c)return;
   await onLine(c);
   if(S.sim||String(c.probe?.board).toLowerCase()!=="dm32")throw Error("Connect a physical DM32 with FF12 support");
   const {writeBank}=await import("./ff12-transfer.js");
   const result=await withProgress("Write separate talkgroup bank",(bar,signal)=>writeBank(c.transport,rows,(n,total)=>bar.set(n,total),signal));
   say("Talkgroup bank: "+result.verified+" verified; "+result.added+" added. Legacy codeplug unchanged.","ok");
  }catch(e){say("Talkgroup bank transfer stopped: "+e.message,"bad");await dropConnection();}
 });
}
function api() {''')
patch('get model() { return S.model; },','get model() { return S.model; }, ffWriteBank,')
# Report startup failures instead of leaving the editor on Loading indefinitely.
patch('start();','''start().catch(e=>{
 console.error("VK2FOX CPS startup",e);
 const n=document.createElement("p");
 n.textContent="CPS startup failed: "+(e?.message||String(e))+". Your saved workspace has not been cleared.";
 n.setAttribute("role","alert");
 root.prepend(n);
});''')
# Native table controls use an independent editable contact limit.
s=s.replace("LIMITS.contacts","20000")
# Native APRS settings in both public and engineering editors.
s=s.replace('function radioTab() {',"\nasync function nativeAprsSettings() {\n return exclusive(async()=>{\n  try {\n   const c=await connect();if(!c)return;\n   await onLine(c);\n   if(S.sim||String(c.radio?.id||\"\").toLowerCase()!==\"dm32\")throw Error(\"Connect a physical DM32 running FrankenFox (detected: \"+String(c.radio?.id||c.transport.probe?.board||\"unknown\")+\").\");\n   const link=c.transport.link;\n   if(!link||typeof link.request!==\"function\")throw Error(\"Native APRS protocol unavailable\");\n   const read=async()=>{\n    const bytes=await link.request(9,new Uint8Array([14]));\n    if(bytes.length<5)throw Error(\"Incomplete APRS reply\");\n    const kv=Object.fromEntries(new TextDecoder().decode(bytes.subarray(5)).split(\"\\n\").filter(x=>x.includes(\"=\")).map(x=>[x.slice(0,x.indexOf(\"=\")),x.slice(x.indexOf(\"=\")+1).trim()]));\n    if(kv[\"aprs.built\"]!==\"1\")throw Error(\"APRS not available\");\n    return kv;\n   };\n   const paths=[\"\",\"WIDE1-1\",\"WIDE1-1,WIDE2-1\",\"WIDE2-1\",\"WIDE2-2\"];\n   const vias=[\"rf\",\"dmr\",\"both\"];\n   const spec=[\n    [\"region\",\"Region\",1,0,6,[\"North America\",\"Europe\",\"Australia\",\"New Zealand\",\"Japan\",\"China\",\"Custom\"]],\n    [\"ssid\",\"SSID\",3,0,15],[\"interval_s\",\"Beacon interval (seconds)\",7,0,65535],\n    [\"smart\",\"SmartBeaconing\",8,0,1,[\"Off\",\"On\"]],[\"via\",\"Transport\",9,0,2,vias],\n    [\"dmr_dst\",\"DMR destination ID\",10,1,16777215],[\"level\",\"AFSK level\",11,0,100],\n    [\"path\",\"Digipeater path\",12,0,4,paths],[\"distance_m\",\"Distance trigger (m)\",16,0,65535],\n    [\"rx\",\"Receive\",17,0,1,[\"Off\",\"On\"]],[\"tx\",\"Automatic beacon TX\",0,0,1,[\"Off\",\"On\"]]\n   ];\n   const numeric=(kv,key)=>{const v=kv[\"set.aprs_\"+key];if(v===undefined)throw Error(\"Missing radio field \"+key);return key===\"via\"?vias.indexOf(v):key===\"path\"?paths.indexOf(v):/^\\d+$/.test(v)?Number(v):NaN;};\n   const before=await read();\n   const uid=c.uid;\n   if(!uid)throw Error(\"Radio identity unavailable; cannot safely verify writes\");\n   const fields=spec.map(([key,label,id,min,max,opts])=>{\n    const v=numeric(before,key);\n    if(!Number.isInteger(v)||v<min||v>max)throw Error(\"Unexpected radio value for \"+label);\n    const control=opts?h(\"select\",{},...opts.map((o,i)=>h(\"option\",{value:String(i)},o||\"None\"))):h(\"input\",{type:\"number\",min,max,step:1});\n    control.value=String(v);\n    return {key,label,id,min,max,v,control};\n   });\n   const status=h(\"p\",{role:\"status\"},\"Read from radio. Changes here are separate from APRS codeplug profiles.\");\n   let saving=false;\n   const d=dialog(\"Radio APRS Settings\",[status,...fields.map(f=>h(\"label\",{class:\"form-row\"},f.label,f.control)),h(\"p\",{},\"Custom frequency, callsign, symbol and GPS position are not edited here. Use the radio menu for those. Existing custom frequency is preserved.\")],\"Write and verify\",async close=>{\n    if(saving)return;saving=true;\n    try{\n     const changed=fields.map(f=>({...f,next:f.control.value.trim()===\"\"?NaN:Number(f.control.value)}));\n     if(changed.some(f=>!Number.isInteger(f.next)||f.next<f.min||f.next>f.max))throw Error(\"Invalid setting\");\n     const writes=changed.filter(f=>f.next!==f.v);\n     if(writes.some(f=>f.key===\"region\"&&f.next===6))throw Error(\"Set custom frequency on the radio first\");\n     if(!writes.length){status.textContent=\"No changes.\";return;}\n     if(!confirm(\"Write \"+writes.length+\" native APRS settings? Automatic beacons may transmit if enabled.\"))return;\n     await exclusive(async()=>{\n      await onLine(c);\n      if(c.uid!==uid||S.conn!==c)throw Error(\"Radio changed. Reopen settings.\");\n      const current=await read();\n      if(fields.some(f=>numeric(current,f.key)!==f.v))throw Error(\"Radio settings changed. Reopen settings before writing.\");\n      // Disable automatic beaconing first if explicitly requested; enable last.\n      writes.sort((a,b)=>(a.key===\"tx\"?(a.next?1:-1):0)-(b.key===\"tx\"?(b.next?1:-1):0));\n      for(const f of writes){const p=new Uint8Array(6);p[0]=5;p[1]=f.id;new DataView(p.buffer).setUint32(2,f.next,true);await link.request(0x11,p);}\n      const actual=await read();\n      const mismatch=changed.filter(f=>numeric(actual,f.key)!==f.next);\n      if(mismatch.length)throw Error(\"Read-back mismatch: \"+mismatch.map(f=>f.label).join(\", \"));\n      say(\"Native APRS settings verified on radio.\",\"ok\");close();\n     });\n    }catch(e){status.textContent=\"Write not verified; some changes may have been applied. Close and read again. \"+e.message;}\n    finally{saving=false;}\n   },()=>{}, {cancel:\"Close\"});\n  }catch(e){say(\"Native APRS settings: \"+e.message,\"bad\");}\n });\n}\n\nfunction radioTab() {",1)
patch('button(t("editor.read"), readRadio),','button(t("editor.read"), readRadio), button("Radio APRS Settings", nativeAprsSettings),')
# Save the engineering editor separately. The public editor must not import protected modules.
engineering=s
engineering=engineering.replace('const root = document.getElementById("editor");','const root = document.getElementById("editor");')
(p.parent/"engineering.js").write_text(engineering,encoding="utf-8")
# Public view preserves local draft compatibility and legacy radio-write safety but hides advanced tools.
lines=s.splitlines()
lines=[line for line in lines if not line.startswith('import { openPiStar,')]
s="\n".join(lines)+"\n"
s=s.replace(', button("Auto import Pi-Star TGs", () => openLibrary(api()), { primary: true }), button("Add TGs to radio codeplug", () => openPiStar(api()))','')
s=s.replace('button("Pi-Star Library", () => openLibrary(api()), { primary: true }), button("Separate TG bank", () => openExpanded(api())), button("Move expanded TGs out of codeplug", () => recoverLegacyWorkspace(api())), button("Save expanded project", () => saveExpandedProject()),','')
s=s.replace(' button("Merge channels / zones", () => mergeInput.click()), mergeInput,','')
# Remove the engineering merge implementation and its input, not merely its button.
start=s.index("async function mergeChannelZones(file) {")
end=s.index("function renderToolbar(errors)",start)
s=s[:start]+s[end:]
s="\n".join(line for line in s.splitlines() if "const mergeInput =" not in line)+"\n"
start=s.index("async function ffWriteBank(rows)")
end=s.index("function api() {",start)
s=s[:start]+s[end:]
s=s.replace('get model() { return S.model; }, ffWriteBank,','get model() { return S.model; },')
# Keep protection against truncating a saved expanded project, and direct its owner to engineering.
s=s.replace("Use Save expanded project.","Open Engineering to save the expanded project.")
s=s.replace("Use Save expanded project; legacy export cannot preserve expanded records.","Open Engineering; legacy export cannot preserve expanded records.")
p.write_text(s,encoding="utf-8")
model=p.parent.parent/"codeplug/model.js"
m=model.read_text()
assert m.count("assignNumbers(m.contacts, LIMITS.contacts);")==1
m=m.replace("assignNumbers(m.contacts, LIMITS.contacts);","assignNumbers(m.contacts, 20000);")
assert m.count('["contacts", LIMITS.contacts]')==1
m=m.replace('["contacts", LIMITS.contacts]','["contacts", 20000]')
assert m.count("export function encode(m) {")==1
m=m.replace("export function encode(m) {","export function encode(m) {\n if(m.contacts.length>1024||m.contacts.some(c=>c.number>1024))throw Error(\"Expanded contacts must use the project encoder; legacy binary export refused.\");")
model.write_text(m)
for name in ("kpg.js","columns.js"):
 q=p.parent/name
 if q.exists():q.write_text(q.read_text().replace("LIMITS.contacts","20000"))

shutil.copy2(pathlib.Path(__file__).resolve().parents[1]/"web-cps/pistar-vk2fox.js",p.parent/"pistar-vk2fox.js")
shutil.copy2(pathlib.Path(__file__).resolve().parents[1]/"web-cps/pistar-library.js",p.parent/"pistar-library.js")

shutil.copy2(pathlib.Path(__file__).resolve().parents[1]/"web-cps/ff12-transfer.js",p.parent/"ff12-transfer.js")
