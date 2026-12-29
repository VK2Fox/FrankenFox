#include "../firmware/signals/pocsag.h"
#include <assert.h>
#include <stdio.h>
static uint32_t code(uint32_t data){
 uint32_t word=data<<11;unsigned poly=word>>1;
 for(int i=30;i>=10;i--)if(poly&(1u<<i))poly^=0x769u<<(i-10);
 word|=poly<<1;unsigned parity=0;for(unsigned i=0;i<32;i++)parity^=(word>>i)&1u;
 return word|parity;
}
static ff_pocsag_event send(ff_pocsag*s,uint32_t word,bool invert){
 ff_pocsag_event e={0};for(int n=31;n>=0;n--){ff_pocsag_event x=ff_pocsag_bit(s,((word>>n)&1u)!=invert);if(x.kind)e=x;}return e;
}
int main(void){
 const uint32_t sync=0x7cd215d8,idle=0x7a89c197;
 assert(ff_pocsag_check(sync));assert(ff_pocsag_check(idle));assert(!ff_pocsag_check(sync^1));
 for(unsigned inv=0;inv<2;inv++){
  ff_pocsag s;ff_pocsag_init(&s,inv);assert(send(&s,sync,inv).kind==FF_POCSAG_SYNC);
  for(int i=0;i<4;i++)assert(send(&s,idle,inv).kind==FF_POCSAG_IDLE);
  uint32_t addr=code((12345u<<2)|3u);assert(ff_pocsag_check(addr));
  ff_pocsag_event e=send(&s,addr,inv);assert(e.kind==FF_POCSAG_ADDRESS&&e.ric==12345u*8u+2&&e.function==3);
  uint32_t payload=code((1u<<20)|0xabcde);
  e=send(&s,payload,inv);assert(e.kind==FF_POCSAG_PAYLOAD&&e.payload==0xabcde);
  for(int i=6;i<16;i++)assert(send(&s,payload,inv).kind==FF_POCSAG_PAYLOAD);
  assert(send(&s,sync,inv).kind==FF_POCSAG_SYNC);
  assert(send(&s,payload,inv).kind==FF_POCSAG_PAYLOAD);
  assert(send(&s,payload^8,inv).kind==FF_POCSAG_BAD);
  assert(send(&s,payload,inv).kind==FF_POCSAG_NONE);
  for(int i=3;i<16;i++)send(&s,idle,inv);
  assert(send(&s,0,inv).kind==FF_POCSAG_BAD);
  assert(send(&s,sync,inv).kind==FF_POCSAG_SYNC);
 }
 puts("POCSAG RX bit framing, both polarities, BCH/parity rejection and cross-batch tracking passed");
}
