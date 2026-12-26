# Receive-only signal development (v1.6 engineering)

POCSAG: standalone original bitstream framer and BCH/parity validator based on ITU-R M.584. It emits address/function and raw 20-bit payload events, tracks message continuation across valid batch sync, and invalidates address context on corrupt data. Both polarities are tested with synthetic data. No error correction, text rendering, baud recovery, RF demodulation, DM32 interrupt or UI integration, no frequency list, no transmitter. It is not yet a radio application.

Next: validate a controlled test-bitstream and sample timing, then a receive-only hardware path at 512/1200/2400 baud, memory-bounded buffering and an on-radio UI. User-authorized test transmissions and data only. FLEX remains planned and requires its own decode path; do not claim POCSAG implies FLEX.

Reference: https://www.itu.int/rec/R-REC-M.584/en
