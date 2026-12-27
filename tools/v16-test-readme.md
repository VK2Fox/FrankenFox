# FrankenFox v1.6 RC1 — Signal Tools bench candidate

Experimental DM-32UV application, no codec included, no physical RF validation. No automatic flashing. Use verified backups and recovery before writing. Not for emergency or operational use.

## Changes from v1.5 RC1
- Enable the pinned RadioFoundry/DM32-nxdn-p25 native Frequency Scan (MONITOR_SCAN) and RSSI Graph (RSSI_GRAPH) tools. Maintain FM, DMR, P25, NXDN, YSF, M17, D-STAR, GPS, APRS and FF12/2. No removal of existing enabled functions to make room.
- Native scan is a tuned sweep, not an instantaneous wideband spectrum analyser. RSSI is uncalibrated until checked against a test source. No new transmit feature enabled.
- Matching simulator built from the same prepared source and resolved feature flags. Web CPS uses the verified RC1 FF12/2 client; the data layout and protocol are unchanged.
- POCSAG host alpha remains separate. No POCSAG RF/SSB/FLEX/CW/waterfall functionality is asserted in this image.

## Suggested bench test
1. Open the matching simulator first. Find Tools → Frequency Scan and Tools → RSSI Graph. Verify menus, navigation, cancellation and return to previous screen.
2. Back up firmware, codeplug, calibration and applicable flash regions. Confirm model/recovery on a spare compatible DM-32UV. Stop if detection or recovery is uncertain.
3. If compatible, flash from the engineering loader with risk/backup gates intact. Reboot and read back settings; verify v1.5 channel, bank, APRS and digital receive regressions.
4. Use a controlled authorised RF source or shielded bench setup. Sweep a small known receive band at a suitable step; compare held frequency and RSSI with known input, check no unintended TX while scanning, and confirm exit restores state. Compare two or more attenuated levels on the RSSI graph; do not treat dBm readings as calibrated until measured.
5. Report hardware revision, hash, frequency range, observed RSSI and any failures in https://github.com/VK2Fox/FrankenFox/issues/3. Retain v1.5 RC1 and v1.4 recovery options; no rollback by writing another radio's calibration.

Credits: RadioFoundry and DM32-nxdn-p25 contributors; corresponding source and licence files included.
