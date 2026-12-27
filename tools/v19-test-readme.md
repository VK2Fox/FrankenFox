# FrankenFox v1.9 RC1 — swept RSSI spectrum
Engineering candidate for compatible DM-32UV hardware only. User confirmed v1.8 works. Back up codeplug, calibration and firmware; verify v1.8 recovery before flashing. Do not use for operational or emergency communication.

## New radio and simulator function
Menu → Tools → Fox Hunt. Up cycles fixed frequency, 250 kHz, 500 kHz and 1 MHz sweep spans. Type the centre frequency and press OK. The receive-only sweep measures 21 sequential positions at 12.5, 25 or 50 kHz spacing; each tune settles before RSSI is read. A bar graph presents the most recent reading at each position. Missing readings remain blank. This is a narrowband sequential RSSI sweep, not a calibrated FFT spectrum or waterfall. The simulator uses synthetic RSSI, not genuine RF. Back restores the previous channel. PTT is blocked while active. Fixed Fox Hunt behaviour, history, peak, reference and experimental LNA-off attenuation are retained; attenuation is not used in sweep mode.

## Hardware test
1. Verify fixed Fox Hunt is unchanged. Select each span and confirm frequency and band-edge validation.
2. Use a controlled RF test source within the sweep. Confirm the peak is near the source frequency and moves with the centre frequency. Check that Back restores the channel and that transmit is inhibited during the sweep.
3. Verify FM, DMR, GPS, APRS, browser CPS and the existing FF12/2 banks. Keep v1.8 available for recovery.

Storage remains 1,024 legacy channels/contacts; two experimental separate 10,000-slot banks. The native channel layout cannot be extended contiguously without overwriting contact storage. No change to flash format. The POCSAG decoded-bit parser is host-tested only; no RF paging, FLEX, FFT or waterfall support is claimed. The radio image omits proprietary codecs. The current candidate is not hardware validated.

Credits: RadioFoundry and DM32-nxdn-p25 contributors. Corresponding source and licences included.
