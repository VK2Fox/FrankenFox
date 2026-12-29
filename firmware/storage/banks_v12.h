/* v1.2 independent bank prototype. Relative offsets only; not a physical flash driver. */
#ifndef FF_BANKS_V12_H
#define FF_BANKS_V12_H
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#define FF12_CAP 10000u
#define FF12_REGION 1048576u
#define FF12_HEADER 4096u
#define FF12_RECORD 32u
#define FF12_STRIDE 327680u
typedef enum { FF12_CONTACT=0, FF12_TG=1 } ff12_bank;
typedef bool (*ff12_read)(void *,uint32_t,void *,uint32_t);
typedef bool (*ff12_write)(void *,uint32_t,const void *,uint32_t);
typedef struct {void *ctx;ff12_read read;ff12_write write;} ff12_io;
_Static_assert(FF12_HEADER+FF12_CAP*FF12_RECORD<=FF12_STRIDE,"bank overflow");
_Static_assert(2*FF12_STRIDE<=FF12_REGION,"region overflow");
static inline bool ff12_offset(ff12_bank bank,uint32_t slot,uint32_t *off){
 if(!off||(bank!=FF12_CONTACT&&bank!=FF12_TG)||!slot||slot>FF12_CAP)return false;
 *off=(uint32_t)bank*FF12_STRIDE+FF12_HEADER+(slot-1)*FF12_RECORD;return true;
}
static inline uint32_t ff12_crc(const uint8_t *p,unsigned n){
 uint32_t c=~0u;while(n--){c^=*p++;for(unsigned i=0;i<8;i++)c=(c>>1)^((0u-(c&1u))&0xedb88320u);}return ~c;
}
static inline void ff12_le(uint8_t *p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
static inline uint32_t ff12_num(const uint8_t *p){return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static inline bool ff12_valid(ff12_bank bank,const uint8_t *r){
 uint32_t id=ff12_num(r+16);unsigned mode=r[20];
 if(mode<1||mode>3||!id||id>(mode==1?(bank==FF12_TG?16777214u:16776415u):65519u+(bank==FF12_TG?16u:0u)))return false;
 bool pad=false;for(unsigned i=0;i<16;i++){if(!r[i])pad=true;else if(pad||r[i]<32||r[i]>126)return false;}
 return r[0]!=0 && r[21]<=1;
}
static inline bool ff12_ready(const ff12_io *io){
 static const uint8_t magic[8]={'O','D','R','N','F','F','1','2'};uint8_t h[8],j[8];
 return io&&io->read&&io->read(io->ctx,0,h,8)&&io->read(io->ctx,FF12_STRIDE,j,8)&&!memcmp(h,magic,8)&&!memcmp(j,magic,8);
}
/* Explicit initialization on wholly erased region only; never migrates or overwrites FFCT. */
static inline bool ff12_init(const ff12_io *io){
 static const uint8_t magic[8]={'O','D','R','N','F','F','1','2'};uint8_t b[256];
 if(!io||!io->read||!io->write)return false;
 for(uint32_t a=0;a<FF12_REGION;a+=sizeof b){if(!io->read(io->ctx,a,b,sizeof b))return false;for(unsigned i=0;i<sizeof b;i++)if(b[i]!=255)return false;}
 return io->write(io->ctx,FF12_STRIDE,magic,8)&&io->write(io->ctx,0,magic,8)&&ff12_ready(io);
}
/* Distinguish vacant flash from corrupt records and transport failures. */
typedef enum { FF12_IO_ERROR=0, FF12_PRESENT=1, FF12_VACANT=2, FF12_CORRUPT=3 } ff12_status;
static inline ff12_status ff12_inspect(const ff12_io *io,ff12_bank bank,uint32_t slot,uint8_t r[32]){
 uint32_t a;if(!r||!ff12_offset(bank,slot,&a)||!ff12_ready(io)||!io->read(io->ctx,a,r,32))return FF12_IO_ERROR;
 bool blank=true;for(unsigned i=0;i<32;i++)if(r[i]!=255){blank=false;break;}
 if(blank)return FF12_VACANT;
 return ff12_valid(bank,r)&&ff12_num(r+28)==ff12_crc(r,28)?FF12_PRESENT:FF12_CORRUPT;
}
static inline bool ff12_get(const ff12_io *io,ff12_bank bank,uint32_t slot,uint8_t r[32]){
 return ff12_inspect(io,bank,slot,r)==FF12_PRESENT;
}
/* Only vacant records; caller must provide journaled, bounded writes and lock. */
static inline bool ff12_add(const ff12_io *io,ff12_bank bank,uint32_t slot,const uint8_t r[28]){
 uint32_t a;uint8_t b[32],check[32];
 if(!r||!ff12_offset(bank,slot,&a)||!ff12_ready(io)||!io->write||!ff12_valid(bank,r)||!io->read(io->ctx,a,b,32))return false;
 for(unsigned i=0;i<32;i++)if(b[i]!=255)return false;
 memcpy(b,r,28);ff12_le(b+28,ff12_crc(b,28));
 return io->write(io->ctx,a,b,32)&&ff12_get(io,bank,slot,check)&&!memcmp(b,check,32);
}
#endif
