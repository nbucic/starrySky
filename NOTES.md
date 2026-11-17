# Sleepy Master v5: working notes

Decisions and open questions live in PROJECT.md (source of truth). This file holds working state only.

## Current phase

- Phase 0 (preparation): done (commit 416bd19).
- Phase 1 (sound): done 2026-11-18, confirmed by Nikola. Verified on the device: test.mp3, Stop, Volume (30 is right),
  stereo "Fire Cracking" decodes and sounds right (decision 18 settled: no conversion needed).
- Known issue: HTTP streaming over Wi-Fi underruns (mixer stops/starts 6x per minute, gaps 1-5 s) at -74 dBm with
  8.5 dB TX. Ping is clean. Pipeline pre-buffers only a fraction of a second. Expected to vanish with SD playback
  (phase 3); if not, try output_power 11/13 dB or moving the device. Waiting for "dalje" before phase 2.
- Phase 2 (SD + upload): flashed OTA 2026-11-18. Card mounts in 1-bit SDMMC (SDHC, 7.9 GB), /file lists the files.
  Upload works but slowly: 0.9 MB in 71 s (~14 KB/s), and the server answers HTTP 500 with body "upload success"
  (file is complete, 938.41 KB). Large files must be copied on the PC (decision 19). Upload code opens and appends
  the file per chunk; keeping it open would be the first speed fix.
- Phase 2 status: accepted by Nikola 2026-11-18 without his own browser upload/restart test, because Wi-Fi in his
  current room is too slow. TODO: retest upload, survival after power cycle, deletion (upload_test.mp3 is still on
  the card) and upload speed somewhere with good Wi-Fi, e.g. near the router or in the final location.
- Next: phase 3 (play from SD; try paths A, B and C, then a comparison for Nikola). Start by re-reading PROJECT.md
  decision 16 and this file.
- sd_file_server is vendored in config/components (patched for 2026.10). Download is disabled: it reads the whole
  file into RAM, so it would crash on sound files. Path A in phase 3 needs a streaming download first.
- Soundscapes are in git-ignored `sounds/` (stereo 44.1 kHz MP3, e.g. "Thunder And Rain.mp3": spaces and title
  case, which matters for the phase 4 naming rule).
- Phase 1 design: i2s_audio speaker (stereo, 44.1 kHz) <- mixer `audio_mixer` <- two resamplers <- speaker
  media_player `sound_player` (internal, MP3 pipelines, volume_max 60 %). Controls: number Volume 0-30 (restored,
  /30 to the player), button Stop, binary_sensor Playing; phase 1 test only: text Test URL + button Play test URL.
  web_server v3 on port 80. wifi power_save_mode none.
- ESPHome 2026.10 has `media_source`, `speaker_source` and `audio_http` components: look at them in phase 3.
- Do not use `mixer_speaker` as an id: it clashes with the C++ namespace (compile error).
- Device IP 192.168.1.114. Wi-Fi only connects with `output_power: 8.5dB` (full power: "Auth Expired", RSSI -76).
- OTA works: `docker compose run --rm stars upload sleepy-master-v5.yaml --device 192.168.1.114`.
  /dev/ttyACM0 disappears when the cable is replugged; re-run usbipd attach for USB.
- Web API needs entity names, e.g. POST /button/Play%20test%20URL/press, /number/Volume/set?value=10.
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

- Long logs go to the scratchpad and are grepped, never pasted.
- ESPHome image: 2026.10.2 (pulled 2026-11-17).

## Hardware facts

- Board: ESP32-S3 DevKitC-1 clone, N16R8, two USB-C ports labelled COM (CH343) and USB. Has IN-OUT solder pads
  (not bridged), so the 5Vin pin only takes power.
- Windows sees the COM port as COM11, usbipd BUSID 6-1. To use it from WSL (needs admin once):
  `usbipd bind --busid 6-1 --force` (USBPcap filter conflict; done 2026-11-17), then from WSL
  `WSL_UTF8=0 WSLENV=WSL_UTF8 usbipd.exe attach --wsl --busid 6-1` (without the env vars usbipd fails to parse
  `wsl --list`). The port appears as /dev/ttyACM0.
- Testing: everything powered from the COM port; amplifier VIN and SD VCC on 3V3.
- Nikola reports the wiring matches PROJECT.md; not confirmed from photos (row offset unclear).
- Soundscape MP3s are not in the repo; ask where they are before the stereo check in phase 1.
- WSL uses NAT networking, so the device cannot reach a server in WSL. Serve test.mp3 from Windows Python instead
  (Windows LAN IP 192.168.1.92, port 8000); Windows firewall must allow it on the private network.
- BLUETOOTH.md (subagent research): ESP32-S3 has no Bluetooth Classic, so no A2DP sink; options documented there.

## Open issues

- Flashing always needs Nikola's explicit "yes" each time; first flash over USB (COM).
