import assert from 'node:assert/strict';
import {writeBank,bankRecord} from '../web-cps/ff12-transfer.js';
const row={number:1,mode:'dmr',id:505,name:'Australia'};
function transport(version,status) {
 let op=0, writes=[], payload;
 const stream={clear(){},async write(data){writes.push([...data]);op=data[2];payload=data;},take(){}};
 const link={async waitFor(fn){const r=new Uint8Array(40);r.set([68,244,op,1]);if(op===0){r[4]=version;r[5]=1;r[6]=39;r[7]=16;}else if(op===4){r[3]=status;r.set(payload.slice(3,6),4);}return fn(r);},async cpsClose(){}};
 return {stream,link,writes};
}
for(const [version,status,match] of [[1,2,/Safe FF12/],[2,0,/corrupt or unreadable/],[2,3,/corrupt or unreadable/]]) {
 const t=transport(version,status);
 await assert.rejects(writeBank(t,[row]),match);
 assert.ok(t.writes.every(x=>x[0]===68&&[0,4].includes(x[2])));
}
assert.throws(()=>bankRecord({...row,number:10001}),/Invalid/);
console.log('FF12/2 fail-closed transfer preflight passed');

function crc(a){let c=0xffffffff;for(const b of a){c^=b;for(let i=0;i<8;i++)c=(c>>>1)^((c&1)?0xedb88320:0);}return (~c)>>>0;}
function safeTransport(initial=new Map()){
 const slots=new Map(initial),writes=[],sequence=[];let request,closed=0;
 const stream={clear(){},async write(data){request=Uint8Array.from(data);sequence.push([...data]);},take(){}};
 const link={async waitFor(fn){if(request[0]===67)return fn(Uint8Array.of(45));let op=request[2],r=new Uint8Array(40);r.set([68,244,op,1]);if(op===0){r.set([2,1,39,16],4);return fn(r);}
 const slot=request[4]*256+request[5];r.set(request.slice(3,6),4);
 if(op===3){assert.ok(!slots.has(slot));const data=request.slice(6,34);slots.set(slot,data);writes.push(slot);}
 const data=slots.get(slot);if(data){r.set(data,8);new DataView(r.buffer).setUint32(36,crc(data),true);}else r[3]=2;
 return fn(r);},async cpsClose(){closed++;}};
 return {stream,link,slots,writes,sequence,get closed(){return closed;}};
}
const two={...row,number:2,id:9,name:'Local'};
let t=safeTransport();assert.deepEqual(await writeBank(t,[row,two]),{verified:2,added:2});
assert.deepEqual(t.writes,[1,2]);assert.equal(t.closed,1);
assert.ok(t.sequence.findIndex(x=>x[0]===67)>t.sequence.findIndex(x=>x[2]===4&&x[5]===2));
assert.deepEqual(await writeBank(t,[row,two]),{verified:2,added:0});
t=safeTransport(new Map([[2,bankRecord({...two,id:999})]]));
await assert.rejects(writeBank(t,[row,two]),/Occupied slot 2/);assert.equal(t.writes.length,0);assert.ok(t.sequence.every(x=>x[0]!==67));
console.log('Successful write/readback, idempotent reimport and full preflight conflict rejection passed');
