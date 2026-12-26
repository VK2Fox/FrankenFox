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
