# FrankenFox v1.5-rc1 — engineering testing ONLY

Source: 399fe8f68f32d3481fb47dc5fb4c3c78dd4bf484. Firmware CI 52028476069; matching web CI 52028475971. Hardware and RF validation remain outstanding. This is a raw DM-32UV application image, not a Baofeng factory updater. Do not flash other models or an unidentified board. Do not use for operational/emergency communications. No automatic installation or public HamHub loader promotion.

## Local testing suite
1. Download the local test suite ZIP; unzip it into a new folder.
2. Open Terminal or Command Prompt in the extracted folder containing the frankenfirmware directory, and run `python3 -m http.server --bind 127.0.0.1 8765` (Windows: `py -m http.server --bind 127.0.0.1 8765`).
3. In desktop Chrome or Edge open http://127.0.0.1:8765/frankenfirmware/radio-ui.html to test the simulator (no radio needed).
4. Local CPS: http://127.0.0.1:8765/frankenfirmware/engine/codeplug/ ; local flasher: http://127.0.0.1:8765/frankenfirmware/engine/flash/ . Engineering CPS: http://127.0.0.1:8765/frankenfirmware/engine/codeplug/engineering.html . Live HamHub directory APIs and restricted tools are not served by this static local server. The independent bank CLI is included.
5. Before considering any write, identify the exact hardware revision, obtain complete verified backups (firmware, codeplug, calibration, both applicable flash regions), keep the original codec and verified recovery workflow. Test only on a spare radio. The flasher has the existing compatibility, integrity, backup and risk gates; do not bypass them or force an image. If board compatibility or recovery is uncertain, stop after simulator/read-only tests. Do not install the raw binary with the Baofeng stock updater.

## Suggested sequence
- Simulator: keypad, screen, menus and native APRS settings.
- Back up and verify, inspect current device and recovery capability.
- If compatible and recovery is verified, perform a controlled bench installation and confirm boot/reboot, existing channels, contact lists, display and basic receive.
- Verify APRS region/readback, settings after reboot. Keep TX disabled until authorised RF checks on a dummy load and calibrated test equipment.
- FF12/2 read-only probe (with matching CLI, pyserial required); existing initialized bank only. Back up bank before write; no forced initialization or erasure. Verify empty/occupied/corrupt status and a small disposable sample readback. Do not use legacy FF12/1 transfer clients with this test. Don't initialize an occupied region.
- Record board, build hash, steps, expected and actual behavior; report at https://github.com/VK2Fox/FrankenFox/issues/2. Keep personal radio backups private.

Legacy channels and contacts remain 1,024. Independent 10,000-slot banks are experimental. POCSAG/FLEX, 4,000 native channels, and v1.7–v2 capabilities are not in this RF binary. Revert with the verified recovery workflow, not by writing a calibration dump from another radio.
