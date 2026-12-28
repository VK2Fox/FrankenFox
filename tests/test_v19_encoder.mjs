// SPDX-License-Identifier: MIT
// Copyright (c) 2026 FrankenFox contributors
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
// Data URL loads the real generated module without relying on a package's module mode.
const source=readFileSync(process.argv[2],"utf8");
const {encoderPreference}=await import("data:text/javascript;base64,"+Buffer.from(source).toString("base64"));
function fixture(legacy=false,deny=false){
 let value=0,reply,opened=false,closed=false,writes=0;
 const stream={clear(){reply=undefined;},async write(bytes){
  const [a,b,c,d]=bytes;
  if(a===67&&b===0){opened=true;reply=Uint8Array.of(45);return;}
  if(a!==68||b!==245)throw Error("unexpected command");
  if(legacy){reply=Uint8Array.of(68,245,0);return;}
  if(c===1){assert(opened);writes++;if(!deny)value=d;}
  reply=Uint8Array.of(68,245,c,deny&&c===1?0:1,1,value);
 },take(n){assert.equal(n,reply.length);reply=undefined;}};
 const link={async waitFor(fn){return fn(reply??new Uint8Array());},async cpsClose(){closed=true;opened=false;}};
 return {transport:{stream,link},check(){return {value,opened,closed,writes}}};
}
let t=fixture();
assert.equal(await encoderPreference(t.transport),0);
assert.equal(await encoderPreference(t.transport,2),2);
assert.deepEqual(t.check(),{value:2,opened:false,closed:true,writes:1});
assert.equal(await encoderPreference(t.transport,2),2);
assert.equal(t.check().writes,1);
t=fixture(true);await assert.rejects(encoderPreference(t.transport,2),/requires FrankenFox v1.9/);
assert.equal(t.check().writes,0);assert.equal(t.check().opened,false);
t=fixture(false,true);await assert.rejects(encoderPreference(t.transport,1));assert.equal(t.check().closed,true);
await assert.rejects(encoderPreference(t.transport,3),/Invalid rotary mode/);
console.log("CPS rotary preference protocol, readback, v1.8 compatibility and refusal tests passed");
