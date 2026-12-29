# FrankenFox v1.9.1 — rotary talkgroups and swept RSSI spectrum
Engineering candidate for compatible DM-32UV hardware only. User confirmed v1.8 works. Back up codeplug, calibration and firmware; verify v1.8 recovery before flashing. Do not use for operational or emergency communication.

## Menu > Talkgroups
Check both pages of a 48-group codeplug, manual entry, favourites and the source shown when selecting Groups on page. This is a filtered page count. Verify after reboot. No migration or bank initialisation required. v1.9 and v1.8 remain available.

## Rotary encoder
Settings > Keys > Rotary encoder: Channel (default), Auto or Talkgroup. In Auto, conventional DMR, NXDN and P25 memory channels browse the independent bank followed by matching codeplug group contacts; other channels and VFOs use normal navigation. Talkgroup mode holds the current channel if unsupported or empty. The selection wraps, remains temporary on the active channel, and displays the name and TG ID. Up/Down remains independent. CPS > Independent radio talkgroups > Rotary encoder setting reads/writes and verifies the preference via the v1.9+ F5 protocol; v1.8 is safely refused. Trunked modes and VFO talkgroup selection are not supported. Verify both directions, empty bank, mode switching, PTT protection and persistence on the radio.

## New radio and simulator function
Menu → Tools → Fox Hunt. Up cycles fixed frequency, 250 kHz, 500 kHz and 1 MHz sweep spans. Type the centre frequency and press OK. The receive-only sweep measures 21 sequential positions at 12.5, 25 or 50 kHz spacing; each tune settles before RSSI is read. A bar graph presents the most recent reading at each position. Missing readings remain blank. This is a narrowband sequential RSSI sweep, not a calibrated FFT spectrum or waterfall. The simulator uses synthetic RSSI, not genuine RF. Back restores the previous channel. PTT is blocked while active. Fixed Fox Hunt behaviour, history, peak, reference and experimental LNA-off attenuation are retained; attenuation is not used in sweep mode.

## Hardware test
1. Verify fixed Fox Hunt is unchanged. Select each span and confirm frequency and band-edge validation.
2. Use a controlled RF test source within the sweep. Confirm the peak is near the source frequency and moves with the centre frequency. Check that Back restores the channel and that transmit is inhibited during the sweep.
3. Verify FM, DMR, GPS, APRS, browser CPS and the existing FF12/2 banks. Keep v1.8 available for recovery.

Storage remains 1,024 legacy channels/contacts; two experimental separate 10,000-slot banks. The native channel layout cannot be extended contiguously without overwriting contact storage. No change to flash format. The POCSAG decoded-bit parser is host-tested only; no RF paging, FLEX, FFT or waterfall support is claimed. The radio image omits proprietary codecs. The current candidate is not hardware validated.

Credits: RadioFoundry and DM32-nxdn-p25 contributors. Corresponding source and licences included.
