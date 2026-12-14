// VK2FOX Pi-Star import, adapted for the upstream RadioWorks editor.
import { LIMITS } from "../codeplug/records.js";
import { newContact } from "../codeplug/model.js";
import { ID_RANGES } from "../codeplug/contactmodes.js";
import { newFolder, FOLDERS_MAX } from "../codeplug/contactfolders.js";
import { readLibrary,storeLibrary,filterLibrary,totals,storeExpanded,RADIO_BANK_CAPACITY } from "./pistar-library.js";
const modes=["dmr","p25","nxdn"];
const label=m=>m.toUpperCase();
const nameFor=(s,id)=>String(s||id).replace(/[^\x20-\x7e]/g,"?").trim().slice(0,LIMITS.name)||String(id);
export function planImport(model,rows,mode,network,query,max=LIMITS.contacts){
 const existing=new Set(model.contacts.filter(c=>!c.trunk&&c.type==="group"&&((c.mode??"any")===mode||(c.mode??"any")==="any")).map(c=>c.id));
 const used=new Set(model.contacts.map(c=>c.number).filter(n=>Number.isInteger(n)&&n>=1&&n<=max));
 const available=Math.max(0,max-model.contacts.length);
 const candidates=[];let duplicate=0,invalid=0,overflow=0,slot=1;
 for(const r of rows){
  if(String(r.protocol).toLowerCase()!==mode||r.kind!=="talkgroup"||(network&&r.network!==network)||query&&![r.name,r.address,r.network,r.description].some(x=>String(x??"").toLowerCase().includes(query)))continue;
  const id=Number(r.address),range=ID_RANGES[mode]?.group;
  if(!/^\d+$/.test(String(r.address))||!range||!Number.isSafeInteger(id)||id<range[0]||id>range[1]){invalid++;continue}
  if(existing.has(id)){duplicate++;continue}existing.add(id);
  if(candidates.length>=available){overflow++;continue}
  while(used.has(slot))slot++;if(slot>max){overflow++;continue}
  candidates.push({number:slot,id,name:nameFor(r.name,id),type:"group",timeslot:0,mode});used.add(slot++);
 }
 return {candidates,duplicate,invalid,overflow,available};
}
export function openPiStar(api){
 const {h,button}=api;
 const mode=h("select",{},...modes.map(m=>h("option",{value:m},label(m))));
 const network=h("select",{},h("option",{value:""},"All networks"));
 const query=h("input",{type:"search",placeholder:"Filter by name, ID or region"});
 const report=h("p",{role:"status",class:"small muted"},"Loading Pi-Star directory…");
 const preview=h("p",{class:"small"});
 let rows=[],ready=false,closed=false,loading=false;
 const update=()=>{const p=planImport(api.model,rows,mode.value,network.value,query.value.trim().toLowerCase());preview.textContent=p.candidates.length+" new / "+p.available+" available slots; "+p.duplicate+" duplicates, "+p.overflow+" over capacity, "+p.invalid+" invalid. Existing contacts will not be replaced.";return p};
 const networks=()=>{network.replaceChildren(h("option",{value:""},"All networks"),...[...new Set(rows.filter(r=>String(r.protocol).toLowerCase()===mode.value&&r.kind==="talkgroup").map(r=>r.network))].sort().map(n=>h("option",{value:n},n)));update()};
 async function load(){if(loading)return;loading=true;ready=false;report.textContent="Loading Pi-Star directory…";try{const res=await fetch("/api/directory",{cache:"no-cache"});if(!res.ok)throw Error("HTTP "+res.status);const data=await res.json();if(!Array.isArray(data.rows)||!Array.isArray(data.report))throw Error("Invalid response");if(closed)return;rows=data.rows;ready=true;const missing=data.report.filter(r=>r.status!=="fresh").map(r=>r.network);report.textContent=rows.length+" directory entries loaded."+ (missing.length?" Unavailable/cached: "+missing.join(", "):"");networks()}catch(e){if(!closed)report.textContent="Directory unavailable: "+e.message}finally{loading=false}}
 mode.onchange=networks;network.onchange=update;query.oninput=update;
 api.dialog("Auto import Pi-Star talkgroups",[h("p",{},"Select a mode and optionally a network or filter. D-STAR, YSF and M17 remain in the separate directory because this codeplug cannot encode them."),h("label",{},"Mode ",mode),h("label",{},"Network ",network),h("label",{},"Search ",query),button("Refresh listings",load),report,preview,h("p",{class:"small muted"},"Import saves to the current CPS workspace using its normal autosave. Read the radio first if you want to retain its existing codeplug; use Write Radio separately after review.")],"Import and store",(close)=>{
 if(!ready){report.textContent="Wait for a successful directory load.";return}
 const p=update();if(!p.candidates.length)return;
 const m=api.model,md=mode.value,folderName=label(md)+" Pi-Star";
 api.change("Import Pi-Star "+label(md),()=>{
  m.folders??=[];
  let folder=m.folders.find(f=>f.name===folderName&&f.kind==="tg"&&f.mode===md&&!f.trunk);
  if(!folder&&m.folders.length<FOLDERS_MAX){folder=newFolder({name:folderName,kind:"tg",mode:md});m.folders.push(folder)}
  for(const c of p.candidates)m.contacts.push(newContact({...c,...(folder?{folder}:{})}));
 });
 close();api.say("Imported "+p.candidates.length+" "+label(md)+" talkgroups into the current workspace. "+p.overflow+" exceeded capacity; "+p.duplicate+" duplicates skipped. Review and Write Radio when ready.","ok");
 },()=>{closed=true},{cancel:"Close"});
 load();
}

export function openLibrary(api){
 const {h,button}=api;
 const mode=h("select",{},h("option",{value:""},"All modes"),...["DMR","P25","NXDN","DSTAR","YSF","M17"].map(m=>h("option",{value:m},m)));
 const network=h("select",{},h("option",{value:""},"All networks"));
 const query=h("input",{type:"search",placeholder:"Search saved entries"});
 const status=h("p",{role:"status"},"Opening stored library…"),summary=h("p",{class:"small"}),body=h("tbody",{}),pageLabel=h("span",{}),prev=button("Previous",()=>{page--;draw()}),next=button("Next",()=>{page++;draw()});
 let saved=[],page=0,closed=false,busy=false;
 const selected=()=>filterLibrary(saved,mode.value,network.value,query.value);
 function draw(){
  const rows=selected(),pages=Math.max(1,Math.ceil(rows.length/100));page=Math.max(0,Math.min(page,pages-1));
  summary.textContent="Stored: "+saved.length+" | "+Object.entries(totals(saved)).map(([m,n])=>m+": "+n).join(" · ")+" | Matching: "+rows.length;
  body.replaceChildren(...rows.slice(page*100,page*100+100).map(r=>h("tr",{},...["protocol","network","kind","address","name"].map(k=>h("td",{},String(r[k]??""))))));
  pageLabel.textContent=" Page "+(page+1)+" of "+pages+" ";prev.disabled=page===0;next.disabled=page>=pages-1;
 }
 function networks(){network.replaceChildren(h("option",{value:""},"All networks"),...[...new Set(filterLibrary(saved,mode.value).map(r=>r.network))].sort().map(n=>h("option",{value:n},n)));page=0;draw()}
 async function load(){if(busy)return;busy=true;try{status.textContent="Fetching complete Pi-Star listings…";const res=await fetch("/api/directory",{cache:"no-cache"});if(!res.ok)throw Error("HTTP "+res.status);const data=await res.json();if(!Array.isArray(data.rows)||!Array.isArray(data.report))throw Error("Invalid directory response");const incoming=filterLibrary(data.rows,mode.value,network.value);saved=await storeLibrary(incoming);if(closed)return;const missing=data.report.filter(r=>r.status!=="fresh");status.textContent="Received "+data.rows.length+" entries; saved "+incoming.length+" matching entries. "+(missing.length?"Incomplete sources: "+missing.map(r=>r.protocol+"/"+r.network).join(", "):"All configured sources reported success.");networks()}catch(e){if(!closed)status.textContent="Import failed: "+e.message}finally{busy=false}}
 mode.onchange=networks;network.onchange=()=>{page=0;draw()};query.oninput=()=>{page=0;draw()};
 const d=api.dialog("Pi-Star Talkgroup Library",[h("p",{},"Full browser library, independent of the radio's 1,024 slots. Select All modes and All networks to store every returned entry. No radio writes."),h("label",{},"Mode ",mode),h("label",{},"Network ",network),button("Import and store all matching TGs",load,{primary:true}),status,summary,h("label",{},"Search ",query),h("div",{style:"overflow:auto;max-height:45vh"},h("table",{},h("thead",{},h("tr",{},...["Mode","Network","Type","ID","Name"].map(x=>h("th",{},x)))),body)),h("div",{},prev,pageLabel,next),button("Export saved library JSON",()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(saved,null,2)],{type:"application/json"}));const a=h("a",{href:url,download:"pistar-library.json"});a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}),button("Store in separate talkgroup bank",()=>{const rows=selected();d.close();mergeMain(api,rows)},{primary:true}),button("Add to legacy radio codeplug (1024 max)",()=>openPiStar(api))],null,()=>{},()=>{closed=true},{cancel:"Close"});
 readLibrary().then(rows=>{if(closed||busy)return;saved=rows;status.textContent="Saved library loaded. Use Import to refresh.";networks()}).catch(e=>{if(!closed)status.textContent="Storage error: "+e.message});
}

export function openExpanded(api,incoming=[]){
 const {h,button}=api;
 const status=h("p",{role:"status"},"Loading expanded codeplug…"),summary=h("p",{}),body=h("tbody",{}),q=h("input",{type:"search",placeholder:"Search talkgroup name or ID"}),mode=h("select",{},...["DMR","P25","NXDN","ALL"].map(m=>h("option",{value:m},m))),pageLabel=h("span",{}),prev=button("Previous",()=>{page--;draw()}),next=button("Next",()=>{page++;draw()});
 let rows=[],page=0,closed=false,busy=true;
 const draw=()=>{const list=rows.filter(r=>(mode.value==="ALL"||r.mode.toUpperCase()===mode.value)&&[r.name,r.id,r.mode,r.network].some(v=>String(v??"").toLowerCase().includes(q.value.toLowerCase())));const pages=Math.max(1,Math.ceil(list.length/100));page=Math.max(0,Math.min(page,pages-1));summary.textContent=rows.length+" / "+RADIO_BANK_CAPACITY+" independent talkgroup slots | "+["dmr","p25","nxdn"].map(m=>m.toUpperCase()+": "+rows.filter(r=>r.mode===m).length).join(" · ")+" | Matching: "+list.length;body.replaceChildren(...list.slice(page*100,page*100+100).map(r=>h("tr",{},...["number","mode","id","name","network"].map(k=>h("td",{},String(r[k]??""))))));pageLabel.textContent=" Page "+(page+1)+" of "+pages+" ";prev.disabled=page===0;next.disabled=page>=pages-1};
 const exportFile=()=>{if(busy)return;if(rows.length>RADIO_BANK_CAPACITY||rows.some(r=>r.number>RADIO_BANK_CAPACITY)){status.textContent="Saved legacy bank exceeds 10,000 slots; export refused rather than renumbering radio records.";return;}const url=URL.createObjectURL(new Blob([JSON.stringify({format:"vk2fox-expanded-contacts/1",capacity:RADIO_BANK_CAPACITY,contacts:rows},null,2)],{type:"application/json"}));const a=h("a",{href:url,download:"frankenfirmware-expanded-contacts.json"});a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
 const d=api.dialog("Independent radio talkgroups",[h("p",{},"Independent talkgroup bank: DMR, P25 and NXDN. Choose a mode or search by ID. Export for the experimental FF12 serial utility; normal Write Radio still transfers only the legacy codeplug."),status,summary,h("label",{},"Mode ",mode),q,h("div",{style:"overflow:auto;max-height:45vh"},h("table",{},h("thead",{},h("tr",{},...["Slot","Mode","ID","Name","Network"].map(x=>h("th",{},x)))),body)),h("div",{},prev,pageLabel,next),button("Import all Pi-Star modes",async()=>{if(busy)return;busy=true;try{status.textContent="Fetching all configured networks…";const res=await fetch("/api/directory",{cache:"no-cache"});if(!res.ok)throw Error("HTTP "+res.status);const data=await res.json();if(!Array.isArray(data.rows)||!Array.isArray(data.report))throw Error("Invalid directory response");await storeLibrary(data.rows);const result=await storeExpanded(data.rows);if(closed)return;rows=result.rows;const missing=data.report.filter(x=>x.status!=="fresh");status.textContent=result.added+" added; "+result.duplicate+" duplicates; "+result.overflow+" over capacity; "+result.unsupported+" unsupported. "+(missing.length?"Incomplete sources: "+missing.map(x=>x.protocol+"/"+x.network).join(", "):"All configured sources reported success.");page=0;draw()}catch(e){if(!closed)status.textContent="Import failed: "+e.message}finally{busy=false}}),button("Export radio talkgroup bank JSON",exportFile),button("Write talkgroup bank to radio",()=>{if(busy||!rows.length)return;if(!confirm("Write "+rows.length+" talkgroups to the independent bank? Existing occupied slots will never be overwritten. Back up the radio first."))return;const copy=rows.slice();d.close();api.ffWriteBank(copy)},{primary:true})],null,()=>{},()=>{closed=true},{cancel:"Close"});
 q.oninput=mode.onchange=()=>{page=0;draw()};
 (async()=>{try{const result=await storeExpanded(incoming);if(closed)return;rows=result.rows;status.textContent="Added "+result.added+" contacts; "+result.duplicate+" duplicate mode/ID entries; "+result.overflow+" exceed capacity; "+result.unsupported+" unsupported or invalid entries. Saved locally.";draw()}catch(e){if(!closed)status.textContent="Expanded codeplug error: "+e.message}finally{busy=false}})();
}

// Full directory imports must not consume legacy contact slots.
export async function mergeMain(api,incoming=null){
 try{
  const source=incoming??(await readLibrary());
  const result=await storeExpanded(source);
  api.say("Separate talkgroup library: "+result.rows.length+" stored; "+result.added+" added; "+result.duplicate+" duplicate; "+result.overflow+" over capacity; "+result.unsupported+" unsupported. Radio codeplug and contacts unchanged. Expanded radio transfer is not enabled.","info");
  openExpanded(api);
 }catch(e){api.say("Talkgroup library import failed: "+e.message,"bad")}
}
export async function recoverLegacyWorkspace(api){
 try{
  const m=api.model,extra=m.contacts.filter(c=>c.number>1024);
  if(!extra.length)return api.say("No expanded records to move.","info");
  const set=new Set(extra),ref=c=>set.has(c)||Number(c?.number??c)>1024;
  if(extra.some(c=>c.type!=="group"||c.trunk||c.folder||c.zone||!modes.includes(c.mode))||[...m.channels,...(m.vfo||[])].some(c=>c&&ref(c.contact))||m.rxLists.some(l=>l.contacts.some(ref)))throw Error("Expanded contacts have references or unsupported metadata. Save expanded project and review manually.");
  if(!window.confirm("Move "+extra.length+" expanded talkgroups to the separate local library? Legacy contact slots and radio settings remain unchanged. Save an expanded project first."))return;
  const result=await storeExpanded(extra.map(c=>({protocol:c.mode.toUpperCase(),kind:"talkgroup",address:String(c.id),name:c.name,network:"Recovered workspace"})));
  if(result.overflow||result.unsupported)throw Error("Library incomplete; workspace unchanged.");
  if(api.model!==m||extra.some(c=>!m.contacts.includes(c)))throw Error("Workspace changed; retry.");
  api.change("Move expanded talkgroups to separate library",()=>{m.contacts=m.contacts.filter(c=>!set.has(c));});
  api.say("Moved "+extra.length+" expanded records to separate library. Review legacy contacts and Problems before writing.","ok");
 }catch(e){api.say("Recovery refused: "+e.message,"bad")}
}
export function mergedTalkgroups(api){
 const {h,button}=api;let page=0;
 const query=h("input",{type:"search",placeholder:"Search main codeplug talkgroups"}),mode=h("select",{},...["all","any","dmr","p25","nxdn"].map(m=>h("option",{value:m},m.toUpperCase()))),body=h("tbody",{}),summary=h("p",{}),prev=button("Previous",()=>{page--;draw()}),next=button("Next",()=>{page++;draw()});
 function draw(){const q=query.value.toLowerCase(),rows=api.model.contacts.filter(c=>c.type!=="private"&&(mode.value==="all"||(c.mode??"any")===mode.value)&&[c.name,c.id,c.number].some(x=>String(x).toLowerCase().includes(q))),pages=Math.max(1,Math.ceil(rows.length/100));page=Math.max(0,Math.min(page,pages-1));summary.textContent=api.model.contacts.length+" / 20,000 main codeplug contacts · "+rows.length+" matching talkgroups · Page "+(page+1)+"/"+pages;body.replaceChildren(...rows.slice(page*100,page*100+100).map(c=>h("tr",{},...[c.number,c.mode??"any",c.id,c.name].map(v=>h("td",{},String(v))))));prev.disabled=page===0;next.disabled=page>=pages-1}
 query.oninput=mode.onchange=()=>{page=0;draw()};draw();return h("div",{},h("p",{class:"notice"},"Expanded main codeplug: radio writes and legacy binary exports blocked. Existing channels and settings remain in this workspace. Expanded talkgroup table is read-only in this development build."),query,mode,summary,h("div",{style:"overflow:auto"},h("table",{},h("thead",{},h("tr",{},...["Slot","Mode","ID","Name"].map(x=>h("th",{},x)))),body)),prev,next)
}
