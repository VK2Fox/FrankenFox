#include "pocsag.h"
#include <string.h>
#define SYNC UINT32_C(0x7cd215d8)
#define IDLE UINT32_C(0x7a89c197)
/* BCH(31,21) and even parity: ITU-R M.584 radio paging code.
 * Reject errors rather than silently guessing a corrected message. */
bool ff_pocsag_check(uint32_t w){
 uint32_t rem=w>>1;
 for(int n=30;n>=10;n--)if(rem&(UINT32_C(1)<<n))rem^=UINT32_C(0x769)<<(n-10);
 if(rem)return false;
 unsigned parity=0;while(w){parity^=w&1u;w>>=1;}return !parity;
}
void ff_pocsag_init(ff_pocsag *s,bool inverted){memset(s,0,sizeof *s);s->invert=inverted;}
ff_pocsag_event ff_pocsag_bit(ff_pocsag *s,bool bit){
 ff_pocsag_event e={0};
 s->shift=(s->shift<<1)|(bit!=s->invert);
 if(!s->locked){
  if(s->bits<32)s->bits++;
  if(s->bits==32&&s->shift==SYNC){s->locked=true;s->bits=0;s->index=0;s->have_address=false;e.kind=FF_POCSAG_SYNC;}
  return e;
 }
 if(++s->bits<32)return e;
 s->bits=0;uint32_t w=s->shift;
 if(s->index==16){
  if(w==SYNC){s->index=0;e.kind=FF_POCSAG_SYNC;}
  else{s->locked=false;s->have_address=false;s->bits=32;e.kind=FF_POCSAG_BAD;}
  return e;
 }
 unsigned index=s->index++;
 if(!ff_pocsag_check(w)){s->have_address=false;e.kind=FF_POCSAG_BAD;return e;}
 if(w==IDLE){s->have_address=false;e.kind=FF_POCSAG_IDLE;return e;}
 if(!(w&UINT32_C(0x80000000))){
  s->ric=((w>>13)&UINT32_C(0x3ffff))*8u+index/2u;
  s->function=(uint8_t)((w>>11)&3u);s->have_address=true;
  e.kind=FF_POCSAG_ADDRESS;e.ric=s->ric;e.function=s->function;return e;
 }
 if(s->have_address){e.kind=FF_POCSAG_PAYLOAD;e.ric=s->ric;e.function=s->function;e.payload=(w>>11)&UINT32_C(0xfffff);}
 return e;
}
