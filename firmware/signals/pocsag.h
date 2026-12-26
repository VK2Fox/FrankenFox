#ifndef FF_POCSAG_H
#define FF_POCSAG_H
#include <stdint.h>
#include <stdbool.h>
/* Receive-only, decoded bit input. Does not access the RF hardware. */
typedef enum { FF_POCSAG_NONE, FF_POCSAG_SYNC, FF_POCSAG_IDLE, FF_POCSAG_ADDRESS, FF_POCSAG_PAYLOAD, FF_POCSAG_BAD } ff_pocsag_kind;
typedef struct { ff_pocsag_kind kind; uint32_t ric; uint8_t function; uint32_t payload; } ff_pocsag_event;
typedef struct {
 uint32_t shift, ric;
 uint8_t bits, index, function;
 bool locked, have_address, invert;
} ff_pocsag;
void ff_pocsag_init(ff_pocsag *s, bool inverted);
bool ff_pocsag_check(uint32_t word);
ff_pocsag_event ff_pocsag_bit(ff_pocsag *s, bool bit);
#endif
