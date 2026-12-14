import assert from "node:assert/strict";
import {mergeLibrary,filterLibrary,totals} from "../web-cps/pistar-library.js";
const rows=Array.from({length:25000},(_,i)=>({protocol:["DMR","P25","NXDN"][i%3],network:"test",kind:"talkgroup",address:String(i+1),name:"TG "+(i+1)}));
const stored=mergeLibrary([],rows);assert.equal(stored.length,25000);assert.equal(mergeLibrary(stored,rows).length,25000);assert.equal(filterLibrary(stored,"DMR").length,8334);assert.equal(totals(stored).P25,8333);assert.equal(filterLibrary(stored,"","","25000").length,1);assert.equal(JSON.parse(JSON.stringify(stored)).length,25000);console.log("25,000 synthetic entries retained; no 1,024 limit");

import {mergeExpanded, RADIO_BANK_CAPACITY} from "../web-cps/pistar-library.js";
const result=mergeExpanded([],rows);
assert.equal(RADIO_BANK_CAPACITY,10000);
assert.equal(result.rows.length,10000);
assert.equal(result.overflow,15000);
assert.deepEqual(result.rows.map(r=>r.number).sort((a,b)=>a-b),Array.from({length:10000},(_,i)=>i+1));
assert.equal(mergeExpanded(result.rows,rows.slice(0,10000)).added,0);
assert.equal(mergeExpanded([], [{protocol:"DMR",kind:"talkgroup",address:"9",name:"a"},{protocol:"P25",kind:"talkgroup",address:"9",name:"b"}]).rows.length,2);
assert.deepEqual([...new Set(result.rows.map(r=>r.mode))],["dmr","p25","nxdn"]);
for(const mode of ["dmr","p25","nxdn"]){const ids=result.rows.filter(r=>r.mode===mode).map(r=>r.id);assert.deepEqual(ids,ids.slice().sort((a,b)=>a-b));}
assert.equal(mergeExpanded([], [{protocol:"DMR",kind:"talkgroup",address:"16777215",name:"invalid"}]).unsupported,1);
console.log("10,000 radio talkgroups, stable slots, overflow and sorted mode separation verified");
