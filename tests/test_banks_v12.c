#include "../firmware/storage/banks_v12.h"
#include <assert.h>
#include <stdio.h>
static uint8_t mem[FF12_REGION];static unsigned writes;static bool fail_read;
static bool rd(void *ctx,uint32_t a,void *b,uint32_t n){(void)ctx;if(fail_read)return false;if(a>sizeof mem||n>sizeof mem-a)return false;memcpy(b,mem+a,n);return true;}
static bool wr(void *ctx,uint32_t a,const void *b,uint32_t n){(void)ctx;if(a>sizeof mem||n>sizeof mem-a)return false;memcpy(mem+a,b,n);writes++;return true;}
int main(void){
 ff12_io io={0,rd,wr};uint8_t r[28]={0},out[32];uint32_t a;
 memset(mem,255,sizeof mem);mem[sizeof mem-1]=0;assert(!ff12_init(&io)&&writes==0);mem[sizeof mem-1]=255;
 assert(ff12_inspect(&io,FF12_TG,1,out)==FF12_IO_ERROR);assert(ff12_init(&io));assert(ff12_inspect(&io,FF12_TG,1,out)==FF12_VACANT);fail_read=true;assert(ff12_inspect(&io,FF12_TG,1,out)==FF12_IO_ERROR);fail_read=false;assert(!ff12_init(&io));assert(!ff12_offset(FF12_TG,10001,&a));assert(!ff12_offset(FF12_CONTACT,0,&a));
 memcpy(r,"Test",4);r[20]=1;
 for(unsigned bank=0;bank<2;bank++)for(unsigned i=1;i<=FF12_CAP;i++){ff12_le(r+16,i+bank*FF12_CAP);assert(ff12_add(&io,(ff12_bank)bank,i,r));}
 for(unsigned bank=0;bank<2;bank++)for(unsigned i=1;i<=FF12_CAP;i++){assert(ff12_get(&io,(ff12_bank)bank,i,out));assert(ff12_num(out+16)==i+bank*FF12_CAP);}
 assert(!ff12_add(&io,FF12_TG,1,r));assert(ff12_offset(FF12_TG,1,&a));mem[a]^=1;assert(!ff12_get(&io,FF12_TG,1,out));assert(ff12_inspect(&io,FF12_TG,1,out)==FF12_CORRUPT);assert(!ff12_add(&io,FF12_TG,1,r));assert(ff12_get(&io,FF12_CONTACT,1,out));assert(ff12_inspect(&io,FF12_CONTACT,1,out)==FF12_PRESENT);
 puts("20,000 independent bank records, bounds, occupied-slot protection and CRC checks passed");
}
