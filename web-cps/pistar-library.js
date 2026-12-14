// Independent browser library; never encoded into the legacy radio image.
export const identity=r=>JSON.stringify([r.protocol,r.network,r.kind,r.address,r.module||""]);
export function mergeLibrary(old, incoming){
 const map=new Map(old.map(r=>[identity(r),r]));
 for(const r of incoming)if(r&&typeof r.protocol==="string"&&typeof r.network==="string"&&typeof r.address==="string"&&typeof r.kind==="string")map.set(identity(r),r);
 return [...map.values()];
}
export function filterLibrary(rows,mode="",network="",query=""){
 const q=query.trim().toLowerCase();
 return rows.filter(r=>(!mode||r.protocol===mode)&&(!network||r.network===network)&&(!q||[r.name,r.address,r.network,r.description].some(x=>String(x??"").toLowerCase().includes(q))));
}
export function totals(rows){const out={};for(const r of rows)out[r.protocol]=(out[r.protocol]||0)+1;return out}
export function openStore(){return new Promise((resolve,reject)=>{const req=indexedDB.open("vk2fox-pistar-library",1);req.onupgradeneeded=()=>req.result.createObjectStore("library");req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error)})}
export async function readLibrary(){const db=await openStore();try{return await new Promise((resolve,reject)=>{const req=db.transaction("library").objectStore("library").get("rows");req.onsuccess=()=>resolve(req.result||[]);req.onerror=()=>reject(req.error)})}finally{db.close()}}
export async function storeLibrary(rows){const db=await openStore();try{return await new Promise((resolve,reject)=>{const tx=db.transaction("library","readwrite"),store=tx.objectStore("library"),req=store.get("rows");let merged;req.onsuccess=()=>{merged=mergeLibrary(req.result||[],rows);store.put(merged,"rows")};tx.oncomplete=()=>resolve(merged);tx.onabort=tx.onerror=()=>reject(tx.error||Error("Library storage failed"))})}finally{db.close()}}

export const RADIO_BANK_CAPACITY=10000;
export const modeOrder=["dmr","p25","nxdn"];
export function sortBank(rows){return rows.slice().sort((a,b)=>modeOrder.indexOf(a.mode)-modeOrder.indexOf(b.mode)||a.id-b.id||a.name.localeCompare(b.name));}
export function mergeExpanded(old,incoming){
 const rows=old.slice(),keys=new Set(rows.map(r=>r.mode+":"+r.id)),used=new Set(rows.map(r=>r.number));let added=0,duplicate=0,overflow=0,unsupported=0,slot=1;
 for(const r of incoming){const mode=String(r.protocol).toLowerCase(),id=Number(r.address),max=mode==="dmr"?16777214:65535;if(!["dmr","p25","nxdn"].includes(mode)||r.kind!=="talkgroup"||!/^\d+$/.test(String(r.address))||!Number.isSafeInteger(id)||id<1||id>max){unsupported++;continue}const key=mode+":"+id;if(keys.has(key)){duplicate++;continue}keys.add(key);if(rows.length>=RADIO_BANK_CAPACITY){overflow++;continue}while(used.has(slot))slot++;if(slot>RADIO_BANK_CAPACITY){overflow++;continue}rows.push({number:slot,id,mode,type:"group",timeslot:0,name:String(r.name||id).replace(/[^\x20-\x7e]/g,"?").trim().slice(0,16)||String(id),network:r.network});used.add(slot++);added++}
 return {rows:sortBank(rows),added,duplicate,overflow,unsupported};
}
export async function storeExpanded(incoming){const db=await openStore();try{return await new Promise((resolve,reject)=>{const tx=db.transaction("library","readwrite"),store=tx.objectStore("library"),req=store.get("expanded-codeplug");let result;req.onsuccess=()=>{result=mergeExpanded(req.result||[],incoming);store.put(result.rows,"expanded-codeplug")};tx.oncomplete=()=>resolve(result);tx.onabort=tx.onerror=()=>reject(tx.error||Error("Expanded storage failed"))})}finally{db.close()}}
