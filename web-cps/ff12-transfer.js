// FF12 direct browser transfer; runs inside the editor's exclusive serial operation.
const bytes=(...x)=>Uint8Array.from(x);
const equal=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
function crc32(a){let c=0xffffffff;for(const b of a){c^=b;for(let i=0;i<8;i++)c=(c>>>1)^((c&1)?0xedb88320:0);}return (~c)>>>0;}
export function bankRecord(r){
 const mode={dmr:1,nxdn:2,p25:3}[r.mode];
 if(!mode||!Number.isInteger(r.number)||r.number<1||r.number>10000||!Number.isInteger(r.id)||r.id<1||r.id>(mode===1?16777214:65535)||typeof r.name!=="string"||!/^[ -~]{1,16}$/.test(r.name))throw Error("Invalid talkgroup slot "+r.number);
 const a=new Uint8Array(28);for(let i=0;i<r.name.length;i++)a[i]=r.name.charCodeAt(i);
 new DataView(a.buffer).setUint32(16,r.id,true);a[20]=mode;return a;
}
export async function writeBank(transport,rows,progress=()=>{},signal){
 const plan=rows.map(r=>({slot:r.number,raw:bankRecord(r)}));
 if(new Set(plan.map(r=>r.slot)).size!==plan.length)throw Error("Duplicate slots");
 const stream=transport.stream,link=transport.link;
 const stop=()=>{if(signal?.aborted)throw Error("Transfer cancelled; verified records retained");};
 async function cmd(op,payload=[],timeout=8000){
  stream.clear();await stream.write(bytes(68,244,op,...payload));
  const r=await link.waitFor(b=>b.length>=40?b.slice(0,40):undefined,timeout);
  if(!r||r[0]!==68||r[1]!==244||r[2]!==op)throw Error("FF12 response missing or invalid");
  stream.take(40);return r;
 }
 const probe=await cmd(0);
 if(probe[3]!==1||probe[4]!==2||probe[6]!==39||probe[7]!==16)throw Error("Safe FF12/2 protocol required. Use the matching v1.5 engineering build; no write performed.");
 if(!probe[5])throw Error("Bank not initialized. Native storage must be inspected before initialization; no write performed.");
 const address=slot=>[1,slot>>8,slot&255];
 function check(r,slot){if(!equal(r.slice(4,7),bytes(...address(slot))))throw Error("Wrong slot response");if(r[3]===1&&new DataView(r.buffer,r.byteOffset,r.byteLength).getUint32(36,true)!==crc32(r.slice(8,36)))throw Error("Invalid readback CRC at "+slot);}
 const pending=[];
 for(let i=0;i<plan.length;i++){stop();const x=plan[i],r=await cmd(4,address(x.slot));check(r,x.slot);if(r[3]===1){if(!equal(r.slice(8,36),x.raw))throw Error("Occupied slot "+x.slot+" differs; no changes made");}else if(r[3]===2)pending.push(x);else throw Error("Slot "+x.slot+" is corrupt or unreadable; no changes made");progress(i+1,2*plan.length);}
 if(!pending.length){progress(2*plan.length,2*plan.length);return {verified:plan.length,added:0};}
 stop();stream.clear();await stream.write(bytes(67,0));
 const ack=await link.waitFor(b=>b.length?b[0]:undefined);
 if(ack!==45)throw Error("Programming session refused");
 stream.take(1);let added=0;
 try{for(const x of pending){stop();const r=await cmd(3,[...address(x.slot),...x.raw,70,70,49,50],60000);check(r,x.slot);if(r[3]!==1||!equal(r.slice(8,36),x.raw))throw Error("Write refused at "+x.slot+"; earlier verified records retained");const verify=await cmd(4,address(x.slot));check(verify,x.slot);if(verify[3]!==1||!equal(verify.slice(8,36),x.raw))throw Error("Readback failed at "+x.slot);added++;progress(plan.length+added,2*plan.length);}}
 finally{await link.cpsClose();}
 progress(2*plan.length,2*plan.length);return {verified:plan.length,added};
}
