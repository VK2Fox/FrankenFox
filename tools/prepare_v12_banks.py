#!/usr/bin/env python3
"""Attach v1.2 banks to the pinned DM32 native region and CPS command namespace.
No boot writes; explicit initialization, append-only records, readback.
"""
import pathlib,sys,shutil
root=pathlib.Path(sys.argv[1])
src=pathlib.Path(__file__).resolve().parents[1]
p=root/"core/codeplug/codeplug.c"
s=p.read_text()
anchor="static uint16_t le16(const uint8_t *p)"
assert s.count(anchor)==1
s=s.replace(anchor,'''#include "banks_v12.h"
static bool ff12_range(uint32_t off,uint32_t n)
{
 const hal_flash_map_t *m=storage_map();
 return m && m->native_addr==0xF00000u && m->native_size==FF12_REGION &&
        off<=FF12_REGION && n<=FF12_REGION-off;
}
static bool ff12_rd(void *ctx,uint32_t off,void *buf,uint32_t n)
{
 (void)ctx;return ff12_range(off,n)&&flash_read(0xF00000u+off,buf,n);
}
static bool ff12_wr(void *ctx,uint32_t off,const void *buf,uint32_t n)
{
 (void)ctx;return ff12_range(off,n)&&storage_ready()&&flash_write(0xF00000u+off,buf,n);
}
static const ff12_io ff12_device={NULL,ff12_rd,ff12_wr};
bool codeplug_ff12_ready(void)
{
 storage_lock();bool ok=ff12_ready(&ff12_device);storage_unlock();return ok;
}
bool codeplug_ff12_init(void)
{
 storage_lock();bool ok=storage_ready()&&ff12_init(&ff12_device);storage_unlock();return ok;
}
unsigned codeplug_ff12_inspect(unsigned bank,uint16_t slot,uint8_t raw[32])
{
 if(bank>1)return 0;
 storage_lock();unsigned status=ff12_inspect(&ff12_device,(ff12_bank)bank,slot,raw);storage_unlock();return status;
}
bool codeplug_ff12_get(unsigned bank,uint16_t slot,uint8_t raw[32])
{
 if(bank>1)return false;
 storage_lock();bool ok=ff12_get(&ff12_device,(ff12_bank)bank,slot,raw);storage_unlock();return ok;
}
/* Read a bounded page of matching talkgroups, avoiding a 20 KB RAM index. */
unsigned codeplug_ff12_page(unsigned mode,uint16_t start,uint16_t *slots,unsigned cap)
{
 if(mode<1||mode>3||start<1||start>FF12_CAP||!slots||!cap)return 0;
 unsigned count=0;uint8_t raw[32];uint32_t off;
 storage_lock();
 if(ff12_ready(&ff12_device)){
  for(uint32_t n=start;n<=FF12_CAP&&count<cap;n++){
   if(!ff12_offset(FF12_TG,n,&off)||!ff12_rd(NULL,off,raw,32))break;
   if(raw[20]==mode&&ff12_valid(FF12_TG,raw)&&ff12_num(raw+28)==ff12_crc(raw,28))slots[count++]=(uint16_t)n;
  }
 }
 storage_unlock();return count;
}
bool codeplug_ff12_add(unsigned bank,uint16_t slot,const uint8_t raw[28])
{
 if(bank>1)return false;
 storage_lock();bool ok=storage_ready()&&ff12_add(&ff12_device,(ff12_bank)bank,slot,raw);storage_unlock();return ok;
}
'''+anchor)
p.write_text(s)
shutil.copy2(src/"firmware/storage/banks_v12.h",p.parent/"banks_v12.h")
p=root/"core/codeplug/codeplug.h"
s=p.read_text()
# Insert declarations before final include guard.
i=s.rfind("#endif");assert i>=0
s=s[:i]+'''unsigned codeplug_ff12_page(unsigned mode,uint16_t start,uint16_t *slots,unsigned cap);
bool codeplug_ff12_ready(void);
bool codeplug_ff12_init(void);
unsigned codeplug_ff12_inspect(unsigned bank,uint16_t slot,uint8_t raw[32]);
bool codeplug_ff12_get(unsigned bank,uint16_t slot,uint8_t raw[32]);
bool codeplug_ff12_add(unsigned bank,uint16_t slot,const uint8_t raw[28]);
'''+s[i:]
p.write_text(s)
p=root/"core/cps/cps_openfw.c";s=p.read_text()
def replace(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError("CPS source marker mismatch: "+a)
 s=s.replace(a,b,1)
# Preserve other D services: intercept only F4, leave their framing untouched.
replace("static int needed(void)",'''/* D F4: independent v1.2 banks; fixed 40-byte response. */
static void ff12_command(size_t n)
{
 uint8_t out[40]={'D',0xF4,n>2?req[2]:0,0};
 unsigned op=out[2];
 if(op==0&&n==3){out[3]=1;out[4]=2;out[5]=codeplug_ff12_ready();out[6]=0x27;out[7]=0x10;}
 else if(op==1&&n==7&&programming&&sector==NULL&&!memcmp(req+3,"FF12",4))
  out[3]=codeplug_ff12_init();
 else if(((op==2||op==4)&&n==6)||(op==3&&n==38&&programming&&sector==NULL&&!memcmp(req+34,"FF12",4))){
  unsigned bank=req[3];uint16_t slot=be16(req+4);
  out[4]=req[3];out[5]=req[4];out[6]=req[5];
  if(op==4)out[3]=codeplug_ff12_inspect(bank,slot,out+8);
  else if(op==2)out[3]=codeplug_ff12_get(bank,slot,out+8);
  else if(codeplug_ff12_add(bank,slot,req+6))out[3]=codeplug_ff12_get(bank,slot,out+8);
 }
 send(out,sizeof out);
}
static int needed(void)''')
replace("switch (req[0]) {\n\tcase 'R':\n\t\treturn 8;",'''if(req[0]=='D' && req_len>=2 && req[1]==0xF4){
  if(req_len<3)return 0;
  switch(req[2]){case 0:return 3;case 1:return 7;case 2:case 4:return 6;case 3:return 38;default:return 3;}
 }
 switch (req[0]) {
 case 'R':
  return 8;''')
replace("case 'D': {","case 'D': {\n  if(n>=2&&req[1]==0xF4){ff12_command(n);break;}")
p.write_text(s)
print("FF12 native storage and explicit CPS protocol integrated")
