# FrankenFox v1.7 RC1 — Fox Hunt

Experimental DM-32UV engineering release. No physical RF validation on this image. Complete backups and verified recovery before flashing; not for emergency/operational use. All enabled v1.6 digital modes, AU APRS, GPS, Frequency Scan, RSSI Graph and FF12/2 bank support are retained at the same capacities.

## Fox Hunt
- Menu → Tools → Fox Hunt (also VFO Quick → Signal tools → Fox Hunt).
- Type the frequency using the number keys (e.g. 146500 for 146.500 MHz or 433500 for 433.500 MHz), then OK starts a fixed-frequency, receive-only measurement. Supported range is 136–174 and 400–480 MHz, limited by the radio's band table.
- Current indicated RSSI, strength bar and highest observed value update while tracking; no scan or protocol classification. Up resets the peak. Back releases RX ownership and restores the previous channel. Reopen to change frequency.
- OK while measuring toggles the experimental RF LNA supply reduction. ATT: Off is normal sensitivity; ATT: LNA off (uncal.) is an experimental reduced-sensitivity mode, **not** a calibrated step attenuator and not a guarantee of a usable signal. The indicated raw RSSI and peak are not corrected in this mode. If the receiver becomes deaf, return ATT to Off and use a suitable external RF attenuator. Do not transmit into receive-only test equipment.
- Firmware uses the existing receive-only monitor interlock; PTT and other TX requests are blocked while the hunt owns the receiver. No codeplug changes. Audio is muted for signal-strength tracking.
- Simulator represents an illustrative change in RSSI, not measured RF attenuation.

## Bench checks
1. Use the matching simulator to set frequency, test strength/peak, switch ATT and exit. Verify the existing firmware tools are still present.
2. With a controlled authorised RF source and suitable test equipment, verify normal RSSI changes as signal level changes, compare ATT Off/LNA off, and confirm normal receive is restored. If LNA off gives no useful signal, don't treat it as a working attenuator.
3. Verify PTT is blocked with the hunt measuring, exit restores your previous frequency/mode and the usual transmit permissions. Test normal DMR and FM reception, loading codeplug, APRS and bank regression.
4. Report observed RF revision, test frequency, RSSI readings and unexpected behaviour. Keep the known working v1.6 and v1.4 recovery releases.

Credits: RadioFoundry and DM32-nxdn-p25 contributors. Corresponding source and licence files included.
