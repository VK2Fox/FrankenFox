# FrankenFox v1.8 RC1 — Fox Hunt reference and history

Experimental DM-32UV engineering release. Nathan confirmed v1.7 works on his radio; v1.8 is a new unverified candidate. Back up firmware, codeplug and calibration, verify recovery, and do not use this test build for operational or emergency communications.

## New in v1.8
- In Menu → Tools → Fox Hunt, enter a VHF or UHF frequency and press OK. A fixed-frequency receive-only session shows live indicated RSSI, a peak, and a six-second nominal signal-history graph (60 samples, at approximately 100 ms intervals).
- Aim the antenna at a reference bearing, wait for a valid reading, then press Down. The reference and signed delta in dB display against subsequent indicated readings. Press Down again to set a new reference. This is a relative comparison, not calibrated field strength or distance.
- Up resets peak only. OK switches the existing experimental LNA-off sensitivity reduction; the graph, reference, and peak clear on gain changes so different gain states are not compared. If no signal is measurable, return gain to normal. LNA-off is not a calibrated step attenuator.
- Back exits, restores the previous channel and releases the receive-only lock. PTT and other TX producers remain blocked during a hunt. No codeplug changes.
- The simulated graph and gain behaviour are illustrative and not measured RF.

## Verify on a radio
1. Open the matching simulator and test the menu, frequency, reference, delta, peak, graph and gain reset. Confirm that invalid readings are not represented as valid samples.
2. With a controlled authorised RF source, capture a reference and compare weaker/stronger signals at fixed gain. Observe the graph as the antenna turns. Confirm that attenuation clears the reference and graph.
3. With suitable test equipment and without transmitting into receive-only equipment, verify the hunt's PTT interlock, exit/restore, normal FM/DMR, APRS, GPS, CPS and bank transfer functions. Keep v1.7 available for recovery.

Existing limits remain unchanged: 1,024 legacy channels and contacts; experimental separate 10,000-entry contact and talkgroup banks. No new POCSAG RF or FLEX path is claimed.

Credits: RadioFoundry and DM32-nxdn-p25 contributors. Corresponding source and licences included.
