"""Install the versioned rotary preference into the exact verified v1.8 web base."""
from pathlib import Path
def replace(path,old,new):
    s=path.read_text()
    if s.count(old)!=1:raise RuntimeError(f"CPS anchor changed: {path}: {old}")
    path.write_text(s.replace(old,new,1))
def install(suite):
    editor=suite/"engine/static/js/editor"
    # Native bank commands and the new preference are separate protocols. Never
    # attempt a write until a read proves the connected radio supports F5/v1.
    transfer=editor/"ff12-transfer.js"
    with transfer.open("a") as f:f.write(r"""
// FrankenFox v1.9 — versioned rotary preference; no codeplug write.
export async function encoderPreference(transport, value=null){
 const {stream,link}=transport;
 if(value!==null&&(!Number.isInteger(value)||value<0||value>2))throw Error("Invalid rotary mode");
 async function cmd(op,mode){
  stream.clear();await stream.write(bytes(68,245,op,...(mode===undefined?[]:[mode])));
  const r=await link.waitFor(b=>b.length>=6?b.slice(0,6):undefined,2500);
  if(!r||r[0]!==68||r[1]!==245||r[2]!==op||r[3]!==1||r[4]!==1||r[5]>2)
   throw Error("Rotary control requires FrankenFox v1.9 or later; request refused");
  stream.take(6);return r[5];
 }
 const old=await cmd(0);
 if(value===null||value===old)return old;
 stream.clear();await stream.write(bytes(67,0));
 const ack=await link.waitFor(b=>b.length?b[0]:undefined);
 if(ack!==45)throw Error("Programming session refused");
 stream.take(1);
 try{
  if(await cmd(1,value)!==value)throw Error("Rotary mode change refused");
  if(await cmd(0)!==value)throw Error("Rotary mode readback mismatch");
  return value;
 }finally{await link.cpsClose();}
}
""")
    app=editor/"engineering.js"
    replace(app,"function api() {",r"""async function ffRotaryPreference(){
 return exclusive(async()=>{
  try{
   const c=await connect();if(!c)return;
   await onLine(c);
   if(S.sim||String(c.probe?.board).toLowerCase()!=="dm32")throw Error("Connect a physical DM32 with v1.9 firmware");
   const {encoderPreference}=await import("./ff12-transfer.js?v=19");
   const current=await encoderPreference(c.transport);
   const select=h("select",{}, ...["Channel","Auto","Talkgroup"].map((name,i)=>h("option",{value:String(i)},name)));
   select.value=String(current);
   dialog("Rotary encoder",[h("p",{},"Channel keeps the existing knob behaviour. Auto chooses talkgroups on supported conventional memory channels and falls back to channel/frequency. Talkgroup never changes channel. The independent bank must contain matching groups."),h("label",{},"Rotary mode ",select)],"Write and verify",close=>{
    const value=Number(select.value);close();
    exclusive(async()=>{try{
     const active=await connect();if(!active||active!==c)throw Error("Radio connection changed; read rotary setting again");
     await onLine(active);
     const result=await encoderPreference(active.transport,value);
     say("Rotary mode verified: "+["Channel","Auto","Talkgroup"][result],"ok");
    }catch(e){say("Rotary setting not verified: "+e.message,"bad");await dropConnection();}});
   });
  }catch(e){say("Rotary setting unavailable: "+e.message,"bad");await dropConnection();}
 });
}
function api() {""")
    replace(app,"get model() { return S.model; }, ffWriteBank,","get model() { return S.model; }, ffWriteBank, ffRotaryPreference,")
    menu=editor/"pistar-vk2fox.js"
    replace(menu,'button("Export radio talkgroup bank JSON",exportFile),','button("Rotary encoder setting",()=>{if(busy)return;d.close();api.ffRotaryPreference()}),button("Export radio talkgroup bank JSON",exportFile),')
    # Cache-bust both modules along the existing import graph.
    import re
    for p in editor.glob("*.js"):
        s=p.read_text()
        n=re.sub(r'((?:engineering|pistar-vk2fox|ff12-transfer)\.js)(?:\?v=[^"\']+)?(?=["\'])',r'\1?v=19',s)
        if s!=n:p.write_text(n)
    for p in (suite/"engine").rglob("*.html"):
        s=p.read_text()
        n=re.sub(r'(engineering\.js)(?:\?v=[^"\']+)?(?=["\'])',r'\1?v=19',s)
        if s!=n:p.write_text(n)
