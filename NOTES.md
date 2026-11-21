# Sleepy Master v5: working notes

Decisions and open questions live in PROJECT.md (source of truth). This file holds working state only.

## Current phase

- Phase 0 (preparation): done (commit 416bd19). Phase 1 (sound): done 2026-11-18, confirmed by Nikola. Verified on the device: test.mp3, Stop, Volume (30 is right),
  stereo "Fire Cracking" decodes and sounds right (decision 18 settled: no conversion needed).
- Phase 2 (SD + upload): flashed OTA 2026-11-18. Card mounts in 1-bit SDMMC (SDHC, 7.9 GB), /file lists the files.
  Upload works but slowly: 0.9 MB in 71 s (~14 KB/s), and the server answers HTTP 500 with body "upload success"
  (file is complete, 938.41 KB). Large files must be copied on the PC (decision 19). Upload code opens and appends
  the file per chunk; keeping it open would be the first speed fix.
- Phase 2 accepted 2026-11-18 without Nikola's own test (slow Wi-Fi). TODO near the router: upload speed, power cycle.
- Phase 3 (play from SD): DONE 2026-11-21 (Nikola), path B. Player is now `speaker_source` (media_player
  `sound_player`) with sources `sd_source` (path B, own component config/components/sd_audio, URI
  `sd://Name.mp3`) and `http_source` (audio_http, path A + test URLs); mixer and 2nd resampler removed.
  Test-only entities: "Test file" + "Play test file", "Wi-Fi off 60 s".
- Path B by logs 2026-11-18: real time, 0 decode errors, SD reads <50 ms; plays to the end, then Playing OFF.
  Sound: Nikola hears crackle and level bursts; HTTP sounded "much better" but that test ran with fewer stuck log
  connections (see below). Nikola suspects speaker/solder; tries another speaker 2026-11-19.
- Gotcha: `timeout ... docker compose run ... logs` leaves the container: `--name sleepy-logs` + `docker rm -f`. Upload fix (201 -> 200) flashed 2026-11-18, upload now returns 200; upstream PR
  n-serrette/esphome_sd_card#44 open. DELETE gave 405 on IDF (only GET/POST/
  OPTIONS registered); local patch: page deletes via POST <file>?action=delete (works, Nikola).
- Verified by Nikola 2026-11-18: path B keeps playing with Wi-Fi off (test button "Wi-Fi off 60 s"), BOOT button
  (GPIO0) stops playback, deleting from /file works. Path A rejected (PROJECT.md 16).
- Path A rejected: httpd blocked for the whole song, froze the device twice.
- Next hardware test (Nikola, 2026-11-19): bridge IN-OUT pads, amp VIN on 5V (SD stays on 3V3), Volume ~10 first;
  test 5V with the old speaker first, then the new speaker (one change at a time); suggested 220-470 uF cap at VIN.
- Path A froze the device right after the speaker started (serial silent, no panic/WDT). Path B on new speaker:
  no freeze, 0 errors; Nikola hears noise and level fading down then up again, as on
  the old speaker, so not the speaker.
- 5V test 2026-11-18 (no bridge; external USB 5V on 5Vin, amp VIN on 5Vin): Sailor Vee via B clean in log,
  Nikola: "much better", but background crackle remains (no cap yet). Via A the web UI and API were blocked
  again; Nikola had to cut power. Nikola: path A "not well thought out".
- Path C FLASHED 2026-11-18 (device now runs it): config/sleepy-master-v5-path-c.yaml (Arduino, same node name, so it
  replaces the main firmware; no /file) + component config/components/audio_i2s_c (ESP32-audioI2S 3.4.7, GPL-3.0).
  Build fixes: esp-dsp 1.8.2 as IDF component, -DCORE_DEBUG_LEVEL=1, fatfs/sdmmc/VFS dir on. Same entity names.
  Both YAMLs share build dir .esphome/build/sleepy-master-v5 (full rebuild when switching). Partition tables differ
  (Arduino adds eeprom/spiffs, NVS moves) but app size is the same 0x7C0000; OTA keeps the device's table. If OTA
  back fails, USB. Log check at Volume 0: SD mounted, Sailor Vee 48 kHz real time, 640 KB buffer full, 0 errors.
- Path C by ear (Nikola, Sailor Vee, Volume 27): flicker remains, but "much cleaner than A and B". Caveat: C plays
  48 kHz natively, B resampled 48->44.1 kHz; fair test = 44.1 kHz file on both. Thunder And Rain (765 MB, 44.1 kHz,
  10 h) via C at Volume 27 and 30: real time, buffer full, 0 errors; Nikola: cleanest so far, flicker still there but much quieter (masked by rain); C1/C2 still needed.
- With C1/C2, I2S on 16/17/18, path C (Nikola 2026-11-21): tone440 at Vol 15 had 2 flickers (maybe a moved
  jumper), plays to end and stops; Thunder at Vol 20 clean; Sailor Vee Vol 20 clean, no flicker (metallic tone =
  speaker). Other speaker: all fine (Nikola). C1/C2 fixed the flicker (confirmed by Nikola 2026-11-21).
- Path B flashed back 2026-11-21 (OTA, 1st try timed out on 3232, retry ok); B with caps: Thunder + Sailor Vee Vol 20
  clean, "no difference from C" (Nikola). Nikola chose B (decision 16). HTTP source + Test URL removed, flashed
  OTA 2026-11-21 (Test URL 404, SD ok). Draft + test plan in PHASE3_BC.md (TODO cells = what to measure next).
- Phase 7 draft (asked early by Nikola, 2026-11-18): images/board-layout.svg/.png, made by images/board-layout.py
  (Fritzing part SVGs in images/parts). Min. 20x22 holes (antenna overhangs ~6 mm). Unverified: ESP row spacing
  (part 25.4 mm, official 22.86), SD module size and pin order, USB-C breakout. Board I2S: DIN 16, BCLK 17, LRC 18
  (straight wires); YAML switched 2026-11-21, path C flashed OTA (SD mounts). web_server ota: false. C1/C2 in. Breadboard
  plan (same pins): images/breadboard-layout.py/.png, in PROJECT.md.
- Noise tests: tests/test_silence.mp3 and tests/test_tone440.mp3 (30 s, mono 44.1 kHz, 64k, tone at -12 dB) are on the card.
- Noise test result (5V, no caps): silence is clean, 440 Hz tone has a light flicker. So the noise depends on the
  signal: likely supply ripple modulating the class D output (Wi-Fi bursts, USB supply). Next: C1/C2, power bank.
- Test files: Sailor Vee.mp3 (CC BY 4.0, Shane Ivers, 48 kHz 320k) on the card; "Sailor Vee 44.mp3" (44.1 kHz) not.
- sd_file_server is vendored in config/components (patched for 2026.10; download streams; Play button for MP3s
  sets "Test file" and presses "Play test file"). Web UI has a "SD card files" link (js_include). All flashed.
- Soundscapes are in git-ignored `sounds/` (stereo 44.1 kHz MP3, e.g. "Thunder And Rain.mp3": spaces and title
  case, which matters for the phase 4 naming rule).
- Controls: number Volume 0-30 (restored), button Stop, binary_sensor Playing. web_server v3; API by entity name,
  e.g. POST /button/Stop/press, /number/Volume/set?value=10 (needs Content-Length: 0).
- Don't use `mixer_speaker` as an id (C++ namespace clash). Device IP 192.168.1.114. Wi-Fi only connects with `output_power: 8.5dB` (full power: "Auth Expired", RSSI -76).
- OTA: `docker compose run --rm stars upload sleepy-master-v5.yaml --device 192.168.1.114`. /dev/ttyACM0 disappears when the cable is replugged; re-run usbipd attach for USB.
- Volume curve: ESPHome maps 0-100 % linearly to -49..0 dB. 60 % = -19.6 dB was far too quiet, so volume_max is
  100 %; Nikola confirmed Volume 30 (0 dB) is right on 3V3 (2026-11-17). Recheck on 5V in the enclosure.

## Files

- `config/sleepy-master-v5.yaml`: features; sets ESP-IDF (common.yaml selects Arduino for the old devices) and
  logger on UART0 (COM port).
- `config/sleepy-master-v5/config.yaml`: name, friendly_name ("Sleep assistant"), board, PSRAM, pin substitutions.
- `tests/test.mp3`: phase 1 test sound (MP3, 44.1 kHz, mono, 60 s).

## Commands that work

```bash
docker compose run --rm stars config sleepy-master-v5.yaml    # validate
docker compose run --rm stars compile sleepy-master-v5.yaml   # build
```

- Long logs go to the scratchpad and are grepped, never pasted. ESPHome image 2026.10.2 (pulled 2026-11-17).

## Hardware facts

- Board: ESP32-S3 DevKitC-1 clone, N16R8, two USB-C ports labelled COM (CH343) and USB. Has IN-OUT solder pads
  (not bridged), so the 5Vin pin only takes power.
- Windows sees the COM port as COM11, usbipd BUSID 6-1. To use it from WSL (needs admin once):
  `usbipd bind --busid 6-1 --force` (USBPcap filter conflict; done 2026-11-17), then from WSL
  `WSL_UTF8=0 WSLENV=WSL_UTF8 usbipd.exe attach --wsl --busid 6-1` (without the env vars usbipd fails to parse
  `wsl --list`). The port appears as /dev/ttyACM0.
- Testing now: external USB 5V on 5Vin (no IN-OUT bridge), amp VIN on 5Vin, SD VCC on 3V3; COM optional.
- WSL NAT: device can't reach WSL; serve test.mp3 from Windows Python (192.168.1.92:8000, firewall: private).
- BLUETOOTH.md: S3 has no BT Classic (no A2DP); option B (2nd ESP32 + mux) is open question 1 in PROJECT.md.

## Open issues

- Flashing always needs Nikola's explicit "yes" each time; first flash over USB (COM).
