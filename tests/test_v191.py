"""Run production group lookup against mocked flash and CPS mode metadata."""
from pathlib import Path
import sys,subprocess
tree=Path(sys.argv[1]).resolve()
source=(tree/'core/codeplug/codeplug.c').read_text()
fixture=(tree/'tests/host/ffEncoderBankTest.c').read_text().split('int main(')[0]
test=fixture+r'''
#define CODEPLUG_CONTACTS_MAX 1024
#define CODEPLUG_KV_VALID 1
#define CODEPLUG_KV_EMPTY 0
#define CONTACT_GROUP 0
typedef int codeplug_kv_state_t;
typedef struct { char name[17]; unsigned id,type; } contact_t;
static contact_t rows[1024];
static uint8_t modes[256];
static int codeplug_kv_info(uint16_t *l,uint16_t *n){*l=*n=0;return 1;}
static int codeplug_kv_get(unsigned key,void *b,unsigned n){assert(key==0x8025);memcpy(b,modes,n);return n;}
static bool codeplug_contact(unsigned i,contact_t *c){*c=rows[i-1];return c->id!=0;}
static bool codeplug_contacts_each(bool (*fn)(uint16_t,const contact_t *,void *),void *ctx){
 for(unsigned i=0;i<1024;i++)if(!fn(i+1,rows[i].id?rows+i:NULL,ctx))break;
 return true;
}
#define storage_lock()
#define storage_unlock()
#define ff12_rd rd
static const ff12_io ff12_device={NULL,rd,wr};
'''+source[source.index('bool codeplug_ff12_get('):source.index('bool codeplug_ff12_add(')]+r'''
int main(void){
 uint16_t slots[64],s=0;uint8_t raw[32];
 memset(flash,255,sizeof flash);
 assert(!codeplug_ff12_search(1,0,1,0,&s,raw));
 for(unsigned i=0;i<48;i++)rows[i]=(contact_t){"Local",i+100,0};
 rows[48]=(contact_t){"Private",500,1};
 rows[49]=(contact_t){"All",0xffffff,2};
 for(unsigned m=1;m<=3;m++){
  assert(codeplug_ff12_page(m,1,slots,24)==24&&slots[23]==10024);
  assert(codeplug_ff12_page(m,10025,slots,64)==24&&slots[23]==10048);
  s=0;
  for(unsigned i=0;i<49;i++){
   assert(codeplug_ff12_search(m,s,1,0,&s,raw));
   assert(ff12_num(raw+16)==100+i%48&&raw[20]==m);
  }
  assert(codeplug_ff12_search(m,s,-1,0,&s,raw)&&s==10048);
 }
 modes[0]=1|(2<<2)|(3<<4);
 assert(codeplug_ff12_page(2,1,slots,64)==46&&slots[0]==10002);
 assert(!codeplug_ff12_search(3,0,1,100,&s,raw));
 assert(ff12_init(&ff12_device));put(&ff12_device,7,1,777);
 assert(codeplug_ff12_search(1,7,1,0,&s,raw)&&s==10001);
 assert(codeplug_ff12_search(1,s,-1,0,&s,raw)&&s==7);
 assert(codeplug_ff12_search(1,s,-1,0,&s,raw)&&s==10048);
 assert(codeplug_ff12_search(1,s,1,0,&s,raw)&&s==7);
 assert(!codeplug_ff12_get(1,10001,raw));
 return 0;
}
'''
out=tree/'build/tg191'
subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined','-Icore','-Ihal','-x','c','-','-o',out],cwd=tree,input=test,text=True,check=True)
subprocess.run([out],check=True)
print('48 groups, pagination, mode tags, private/all-call exclusion and mixed-bank wrap passed')
