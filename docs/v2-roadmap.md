# FrankenFox v2 development programme

No firmware release is implied by this roadmap. Development candidates are quarantined from the public loader until build, simulator, storage migration, RF and recovery checks pass. v1.4 remains the last published experimental firmware at the date this roadmap was drafted.

## v1.5 — Core stability
- [ ] FF12/2 fail-closed expanded-bank transfer (engineering)
- [ ] 4,000 native channels and verified migrations (planned)
- [ ] 10,000 independent contacts and talkgroups with native indexing (planned)
- [ ] APRS settings persistence, Australia defaults and readback (engineering)
- [ ] FD6818 / FD6818B hardware compatibility and calibrated RF tests (planned)
- [ ] Matching CPS, simulator and recovery regression (engineering)
- [ ] Rebase latest compatible RadioFoundry / NXDN-P25 changes (planned)

## v1.6 — Signal tools
- [ ] POCSAG / FLEX receive-only decoders (planned)
- [ ] Spectrum / waterfall / RSSI graph (planned)
- [ ] Fox hunting, frequency and CTCSS/DCS detection (planned)
- [ ] Airband and SSB receive evaluation (planned)

## v1.7 — Digital communications
- [ ] dPMR, YSF WIRES-X rooms, D-STAR and M17 destinations (planned)
- [ ] DMR messaging and mode-specific settings (planned)
- [ ] MMDVM hotspot mode and interoperability (planned)

## v1.8 — GPS and APRS
- [ ] APRS map, messaging and smart beaconing (planned)
- [ ] GPS waypoint and track logs (planned)
- [ ] Satellite passes and Doppler correction (planned)
- [ ] Radiosonde receive evaluation (planned)

## v2.0 — HamHub-connected radio
- [ ] Australian repeater and talkgroup directories (planned)
- [ ] 4,000-channel offline planning workspace (engineering)
- [ ] Location-based repeater selection and shared codeplug exchange (planned)
- [ ] FrankenFox-Pi integration and unified firmware/device catalogue (planned)
- [ ] Modern app navigation; independently validated stable and experimental channels (planned)

## Release gates
- Pin and review upstream changes and accompanying licences; no proprietary codec in artifacts. Do not merge non-commercial source into GPL distributions without permission.
- Audit both RF board revisions and flash layout, calibration ownership, journal, caller IDs, slot and zone indexes. Verify expansion does not overwrite either FF12 bank, stock settings, or calibration. A byte budget is not a physical map.
- Compile, link, prove feature configuration, run stack/size/host tests and build exact-source simulator. Preserve source, manifest and hashes.
- Bench-test every intended RF mode with authorised amateur test equipment and a dummy load; no unapproved transmissions. New modes remain disabled until measured. Test both silicon revisions, interrupted reads/writes, full-capacity power cycles, stock recovery and calibration retention. No emergency-service operational use.
- Separate receiver-only applications from transmission paths. No public-safety system affiliation or TX; PSN monitor stays separate and restricted.
- Stable requires actual documented hardware results; no tag or loader promotion based on compilation alone.

## v1.5 engineering work in this branch
FF12/2 adds explicit vacancy/corruption/I/O status and matching read-only preflight, preserving the on-flash FF12 record layout. Legacy DF4/1 read operations remain but the new write clients require protocol 2. The new build workflow produces engineering-only artifacts without publishing releases. Channel counts remain 1024 until a physical migration design is verified.

## v1.6 first host module
POCSAG receive-only framing and BCH/parity checking implemented and tested with synthetic input. RF reception, UI, text decoding and FLEX are pending. A 4,000-channel relative byte budget is available in `tools/capacity_v15_plan.py`; it assigns no physical addresses.
