# Sleepy Master v5: working notes

Decisions and open questions live in PROJECT.md (source of truth). This file holds working state only.

## Current phase

- Phase 0 (preparation): done, `config` passes. Waiting for Nikola's "dalje" before phase 1.
- Nothing verified on the device yet; nothing flashed.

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
  `usbipd bind --busid 6-1 --force` (USBPcap filter conflict), then `usbipd attach --wsl --busid 6-1`.
- Testing: everything powered from the COM port; amplifier VIN and SD VCC on 3V3.
- Nikola reports the wiring matches PROJECT.md; not confirmed from photos (row offset unclear).
- Soundscape MP3s are not in the repo; ask where they are before the stereo check in phase 1.

## Open issues

- `wifi: power_save_mode` resolves to LIGHT; may need NONE for audio streaming (phase 1/3).
- Flashing always needs Nikola's explicit "yes" each time; first flash over USB (COM).
