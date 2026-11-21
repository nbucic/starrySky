# Faza 3: usporedba puta B i C (nacrt)

Nacrt usporedne analize iz odluke 16 (PROJECT.md). Put A je odbačen 2026-11-18. Ovdje su upisani samo podaci
izmjereni na uređaju ili u buildu. Ono što još nedostaje označeno je s **TODO** i dolazi iz testa u nastavku.

## Što su putovi

| | B: vlastiti `media_source` | C: ESP32-audioI2S |
|---|---|---|
| Framework | ESP-IDF | Arduino (kao IDF komponenta) |
| Kod | `config/components/sd_audio` (~365 redaka) + `config/sleepy-master-v5.yaml` | `config/components/audio_i2s_c` (~234 retka) + `config/sleepy-master-v5-path-c.yaml` |
| Lanac | SD -> `sd_audio` (MP3 dekoder ESPHome-a) -> resampler na 44,1 kHz -> I2S | SD -> biblioteka (čitanje, dekoder, I2S u vlastitom tasku) |
| Frekvencija izlaza | uvijek 44,1 kHz (48 kHz se pretvara) | izvorna frekvencija datoteke |
| Glasnoća | ESPHome, 0-100 % linearno na -49..0 dB | `setVolume` 0-30, krivulja -49 + 49*t dB (ista) |
| `/file` (popis, upload, brisanje, gumb Play) | ima (`sd_file_server`) | nema; trebalo bi ga prenijeti ili napisati |
| Licenca | ESPHome (C++ dio je GPL-3.0) | GPL-3.0 (biblioteka); u praksi bez razlike za kućni uređaj |

## Izmjereno

| Kriterij | B | C |
|---|---|---|
| Stabilnost (bez smrzavanja) | 0 smrzavanja, testovi 18. 11. | 0 smrzavanja, testovi 18. 11. (kraće testirano) |
| Real-time, 48 kHz | 480k okvira / 10 s, 0 grešaka dekodera | real time, buffer pun, 0 grešaka |
| Real-time, 44,1 kHz | 441k okvira / 10 s | Thunder And Rain: real time, 0 grešaka |
| Čitanje sa SD-a | max ~26 ms po čitanju | buffer 640 KB uvijek pun |
| Rad bez Wi-Fi-ja (gumb „Wi-Fi off 60 s“) | svira dalje (Nikola) | nije testirano |
| Svira do kraja i stane, Playing OFF | da (60 s datoteka) | da (ton 30 s, 21. 11.) |
| BOOT zaustavlja | da (Nikola) | nije testirano |
| Web sučelje i API dok svira | rade | rade (Volume i Stop korišteni dok svira) |
| Build: RAM (statički) | 111,6 KB (32,7 %) | 127,3 KB (37,2 %) |
| Build: flash | 1,19 MB (14,6 %) | 2,00 MB (24,6 %) |
| Slobodni heap dok svira | nije mjereno (nema u logu) | ~152 KB, stabilno |
| Slobodni PSRAM dok svira | nije mjereno | ~7,18 MB |
| Stack audio taska | 5,8 KB slobodno od 8 KB | u biblioteci, nije mjereno |
| Zvuk, Sailor Vee (48 kHz) | krčenje i skokovi razine (3V3); na 5 V „puno bolje“, krčenje ostaje | flicker ostaje, „puno čišće nego A i B“ |
| Zvuk, Thunder And Rain (44,1 kHz) | prije C1/C2 nije slušano na 5 V | „najčišći zvuk dosad“, flicker tih |
| **S C1/C2, 21. 11., glasnoća 20** | **Thunder i Sailor Vee čisti, „nema razlike od C“** | **Thunder i Sailor Vee čisti, bez flickera** |

Napomena: B je Sailor Vee svirao uz pretvorbu 48 -> 44,1 kHz, a C bez nje. Zato je pošten test samo s datotekom
od 44,1 kHz.

## Složenost i održavanje

- B: standardni ESPHome pipeline, nadogradnje ESPHome-a ga prate; vlastiti kod je samo izvor (čitanje + dekoder).
- C: build traži zaobilaznice (esp-dsp 1.8.2 kao IDF komponenta, `-DCORE_DEBUG_LEVEL=1`, VFS/fatfs opcije), koje
  nova verzija ESPHome-a ili biblioteke može slomiti. Arduino framework, dok ostatak projekta ide na ESP-IDF.
- C nema `/file`, pa bi upload trebalo riješiti iznova (faza 2 je napravljena za B).
- Faza 4 (popis iz datoteka): u B čitanje mape ide kroz `sd_mmc_card`; u C kroz Arduino `SD_MMC`. Oboje izvedivo.

## Plan poštenog testa (sljedeći put)

Uvjeti za oba puta jednaki: napajanje 5 V na 5Vin, isti zvučnik, po mogućnosti već s C1/C2.

1. C (sada na uređaju, bez flashanja):
   - Thunder And Rain na Volume 27, 60 s; zatim `tests/test_tone440.mp3` (30 s) na Volume 27. Nikola sluša.
   - `tests/test.mp3` (60 s), uz „Wi-Fi off 60 s“: svira li do kraja i stane li sam; Playing OFF u logu.
   - BOOT zaustavlja.
2. Flash glavnog firmwarea (B), uz odobrenje; puni rebuild jer je build mapa zajednička.
   - Za heap/PSRAM: privremeno dodati komponentu `debug:` (sensor `free`, `psram`) ili log u `sd_audio`.
3. B: isti Thunder And Rain i ton od 440 Hz, ista glasnoća. Nikola sluša.
4. Upisati TODO vrijednosti, pa Nikola bira put (odluka 16).

## Rezultat (21. 11. 2026.)

S C1/C2 i I2S na IO16/17/18 oba puta zvuče jednako čisto (Nikola). Flicker je bio od napajanja, ne od puta. Preporuka: B (standardni ESPHome na ESP-IDF-u, ima `/file`, bez zaobilaznih rješenja u buildu). Odluku donosi Nikola.
