# Bluetooth zvučnik za Sleepy Master v5

Istraženo 17. 11. 2026. Odnosi se na ESPHome 2026.10.2 i ESP-IDF v5.5/v6.1.

## Sažetak

- **ESP32-S3 ne može biti Bluetooth zvučnik.** Ima samo Bluetooth LE 5.0, bez Bluetooth Classica (BR/EDR), pa nema
  ni A2DP-a. To je ograničenje hardvera, a ne softvera, i nijedna biblioteka ga ne zaobilazi. Espressif to navodi
  izričito: „ESP32-S3 supports Bluetooth LE only, and does not support Classic Bluetooth or LE Audio.“
- **LE Audio (LC3) na S3 nije opcija.** U ESP-IDF-u LE Audio postoji samo za novije čipove (ESP32-S31, ESP32-H4) i
  zasad je „preview“. iPhone ga za zvučnike ne podržava, a na Androidu ovisi o modelu.
- **Bluetooth zahtijeva klasični ESP32** (WROOM-32 / WROVER) ili gotov Bluetooth prijemnik. ESPHome nema ugrađen
  A2DP sink, ali od kolovoza 2026. postoji vanjska komponenta [PxPert/a2dp_sink](https://github.com/PxPert/a2dp_sink),
  koja se uklapa u `speaker_source` media player.
- **Preporuka:** prvo završiti v5 na S3 kako je planirano. Ako je Bluetooth i dalje potreban, napraviti prototip na
  **zasebnom klasičnom ESP32** (npr. starom `sleepy-master` nakon migracije) koji radi samo kao A2DP prijemnik. Na
  isti MAX98357A spojiti ga preko I2S multipleksera 74LVC157 kojim upravlja S3 (opcija B). Opseg je **M**, a trošak
  1–5 €. Ako je dovoljno „pusti s mobitela“ preko Wi-Fi-ja, Sendspin/Music Assistant ne traži nikakav novi hardver.

## 1. Što čip može

| Čip | BT Classic (A2DP) | LE Audio (LC3) | Napomena |
| --- | --- | --- | --- |
| ESP32 (WROOM-32, WROVER) | da (BR/EDR 4.2) | ne | jedini Espressifov čip koji je danas u prodaji i ima A2DP sink |
| ESP32-S3 (tvoj N16R8) | **ne** | **ne** | samo BLE 5.0; Bluedroid i NimBLE na S3 rade samo LE |
| ESP32-S31 | da | da (preview) | novi čip; ESP-BLE-AUDIO API se još mijenja |

- Prijava na GitHubu da „A2DP radi na S3“ (ESP32-A2DP #420) nije potvrđena i u suprotnosti je s Espressifovom
  dokumentacijom. Arduino `BluetoothSerial` se za S3 ni ne prevodi.
- LE Audio na telefonima: iOS 26 za zvučnike i slušalice koristi samo SBC/AAC preko Classica. Android ga podržava od
  verzije 13, ali samo na nekim modelima. Za uređaj koji mora raditi sa svakim mobitelom LE Audio nije rješenje.

## 2. Opcije

### A. Klasični ESP32-WROVER umjesto S3 (jedna ploča, sve u ESPHome-u)

- **Hardver:** ESP32-WROVER-E DevKit s PSRAM-om (8 MB, od toga je 4 MB adresabilno), oko 8–12 €. Pinovi se mijenjaju:
  I2S se može staviti na bilo koje slobodne GPIO-e. Za SD se preporučuje SPI, jer SDMMC na ESP32 ima fiksne pinove
  (GPIO2/14/15) i strapping probleme. Napajanje ostaje isto.
- **Firmware:** `media_player: platform: speaker_source` s dva izvora: SD (media source iz `esphome_sd_card`, ako
  postoji za `speaker_source`, inače `audio_file`/`audio_http`) i `a2dp_sink` (`media_source` iz PxPert). `volume_max:
  60%` ostaje na media playeru. Komponenta ima `on_connection_state` okidač pa se u YAML-u može napraviti „kad se mobitel
  spoji, zaustavi SD“, a ako SD krene, odspojiti BT (prekidač `bluetooth`).
- **HA:** isti entiteti, plus senzori za naslov, izvođača i stanje veze iz komponente. Promjenom čipa uređaj se mora
  flashati USB-om; `name` i API ključ ostaju isti.
- **Rizici:** veliki. Wi-Fi, BT Classic, MP3 dekoder i SD trebaju puno RAM-a na čipu s manje memorije od S3.
  ESPHome dokumentacija upozorava da Bluetooth/BLE uz audio komponente zna izazvati rušenja. Wi-Fi i BT dijele radio
  na 2,4 GHz pa se može javiti zastajkivanje. Komponenta je nova (kolovoz 2026., jedan autor). Plan v5 (Faza 1–3)
  dijelom se radi iznova.
- **Opseg:** M–L. **Trošak:** 8–12 €.

### B. Zaseban klasični ESP32 kao A2DP prijemnik + I2S mux (preporuka)

- **Hardver:** bilo koji ESP32-WROOM-32. Stari `sleepy-master` (`esp32dev`) oslobodi se kad v5 zamijeni DFPlayer.
  Treba i 74LVC157 (četverostruki 2:1 mux, 3,3 V, oko 1 €; dovoljna su tri kanala: BCLK, LRC, DIN) ili gotova
  „I2S switch“ pločica. Napajanje: oba ESP-a s istih 5 V (zajednička masa, adapter 5 V / 2 A). ESP32 troši oko 100–
  250 mA dok radi BT.
- **Spajanje:** S3 (GPIO5/6/7) ide na ulaz A, ESP32 na ulaz B, a izlaz muxa na MAX98357A. Pin S (odabir) vodi jedan
  slobodan GPIO S3, npr. GPIO4 ili GPIO14 (prema popisu u PROJECT.md, „Pinovi“). ESP32 javlja „mobitel spojen“ na
  drugi slobodni GPIO S3 (binary_sensor) ili preko HA. Svaki ESP je I2S master na svojoj strani; MAX98357A ne treba
  MCLK i prihvaća 8–96 kHz, pa promjena izvora usred rada nije problem.
- **Firmware na ESP32:** ili ESPHome + `a2dp_sink` + `i2s_audio` speaker (ESP-IDF; s ulogom samo za BT stane i bez
  PSRAM-a), ili Arduino/ESP-IDF primjer `a2dp_sink` / biblioteka ESP32-A2DP (pschatzmann). ESPHome je bolji jer
  daje OTA, HA entitete i `number` za glasnoću. Ograničenje od 60 % radi se na ESP32 (`volume_max` ili skaliranje u
  lambdi), jer mux ne mijenja glasnoću.
- **Firmware na S3:** `output: gpio` + `switch` „Izvor: Bluetooth“. Kad se mobitel spoji: `media_player.stop` pa
  prebacivanje muxa. Kad se odspoji: vraćanje na S3. Pravilo prednosti (BT prekida SD, ili SD odbija BT) bira Nikola.
- **HA:** novi uređaj s vlastitim entitetima (BT veza, naslov, glasnoća) i jedan prekidač na v5. Postojeći entiteti
  ostaju nepromijenjeni.
- **Rizici:** dva firmwarea i dva OTA-a. Pucketanje pri prebacivanju muxa (prebacivati dok su oba izvora tihi; SD/MODE
  pin MAX98357A može ga kratko ugasiti). Dodatne žice u kućištu. Wi-Fi + BT na ESP32 bez PSRAM-a je tijesno, ali
  ovdje radi samo BT sink.
- **Opseg:** M. **Trošak:** 0–5 € (stari ESP32 + mux).

### C. Gotov Bluetooth prijemnik (BK3266, MH-M18/M28, KCX…)

- Gotovo svi jeftini moduli (1–4 €) imaju **analogni** izlaz (linijski ili za slušalice). MAX98357A ima samo digitalni
  I2S ulaz pa ga oni ne mogu izravno pokretati. BK3266 interno ima I2S, ali na većini modula nije izveden i nema
  dokumentacije. KCX_BT_EMITTER je predajnik, a ne prijemnik.
- Mogući putovi: a) posebno analogno pojačalo (PAM8403) i relej koji prebacuje zvučnik (BTL izlazi se ne smiju
  spajati paralelno); b) ADC PCM1808 → I2S → mux kao u opciji B. Moduli s pravim I2S izlazom (Microchip BM83, QCC
  ploče) koštaju 15–40 € i traže konfiguraciju.
- Firmware: gotovo ništa. Modul se ne vidi u HA, nema ograničenja glasnoće (osim fiksnog atenuatora), nema „stop SD
  kad se spoji“ osim preko GPIO-a za status koji neki moduli imaju (LED pin).
- **Opseg:** S–M. **Trošak:** 3–40 €. **Rizik:** šum, uvijek uključen modul koji se tijekom noći sam javlja („connected“
  glasovne poruke), druga kvaliteta zvuka.

### D. Bez Bluetootha: Wi-Fi (za usporedbu)

- **Sendspin / Music Assistant:** ESPHome ima `media_source: sendspin` za `speaker_source` (samo ESP32 + ESP-IDF, S3
  podržan). Mobitel pušta preko Music Assistanta i HA aplikacije. Hardver: ništa. Opseg: S–M (prelazak sa
  `speaker` na `speaker_source`).
- **HA media:** `media_player.play_media` s URL-om radi već danas (Faza 1). Spotify, radio i lokalni fajlovi idu
  preko Music Assistanta.
- **AirPlay / Squeezelite:** `squeezelite-esp32` i AirPlay prijemnici zaseban su firmware koji se ne može kombinirati s
  ESPHome-om. Za ovaj uređaj ne vrijedi truda.
- Prednost: nema novog radija ni RAM-a, `volume_max: 60%` vrijedi automatski. Mana: mobitel mora biti na kućnoj mreži
  i treba MA/HA, a „gost s mobitelom“ ne radi.

### E. XY-P15W (BT prijemnik s ugrađenim pojačalom)

- **Što je:** BT 5.0 prijemnik + stereo class-D pojačalo na jednoj pločici (~50 × 33 mm). Prema done.land: BT čip
  JL **AC23C0** (Jieli), pojačalo TI **TPA3110** (D2, 2 × BTL, bez izlaznog filtra). Ostali prodavači čipove ne navode
  (i različite serije mogu imati druge čipove; nepotvrđeno za tvoj primjerak, pogledati natpis na čipovima).
- **Izlaz:** samo **zvučnički (pojačani, BTL)** na vijčanim stezaljkama L/R. Nema linijskog izlaza, nema 3,5 mm, nema
  AUX ulaza, USB/TF reprodukcije ni izvedenog I2S/SPDIF-a. JL čip ima interni DAC; I2S pinovi nisu izvedeni ni
  dokumentirani (nepotvrđeno, nijedan izvor ne spominje pločice za I2S).
- **Snaga:** 8–24 V DC (>26 V uništava TPA3110). 16 W/kanal na 12 V/4 Ω, 10 W/kanal na 12 V/8 Ω, do 30 W/kanal na 24 V
  s hladnjakom. 4 Ω samo na 8–12 V. Zaštita od obrnutog polariteta, kratkog spoja i pregrijavanja (prema prodavačima).
- **Kontrole:** polukružni kotačić (okretanje = glasnoća, pritisak = play/pause; opisi prodavača se razlikuju), plava
  LED. Nema izvedenih pinova za enable/mute/status; TPA3110 ima `SD` i `MUTE` pinove, ali samo na samom čipu
  (lemljenje na nožicu, nepotvrđeno kako su spojeni na ploči). Glasovne poruke uparivanja: nepotvrđeno.
- **Kako bi se spojio:**
  - **Napajanje:** uređaj ima samo 5 V, a modul traži ≥ 8 V → step-up (npr. MT3608 5 → 9–12 V, ≥ 1 A) ili adapter
    12 V + step-down 5 V za S3. Modul napajati preko MOSFET-a/releja koji S3 uključuje (GPIO), da BT nije stalno živ.
  - **Zvučnik:** isti 4 Ω / 3 W zvučnik preko **DPDT releja** (ili dva SPDT) koji ga spaja **ili** na MAX98357A **ili**
    na XY-P15W; BTL izlazi se nikad ne smiju spojiti paralelno, a ni na masu. Prebacivati dok su oba tiha.
  - Koristi se samo jedan kanal (npr. L); drugi ostaje nespojen.
  - Masa: zajednička masa napajanja, ali izlazi zvučnika ostaju odvojeni (BTL). Step-up i class-D mogu unijeti šum/zujanje;
    filtar (LC ili barem 470 µF) na ulazu modula.
- **Firmware:** S3 vidi samo „BT napajanje uključeno/isključeno“ (switch u HA) i stanje releja. Stanje veze nije
  dostupno (osim eventualno preko LED-a, nepotvrđeno). **Limit glasnoće ne provodi ESP32**: 16 W na 12 V lako uništi
  3 W zvučnik. Ograničiti napon (8–9 V), dodati serijski otpornik ili zaključati kotačić; mobitel može poslati punu glasnoću.
- **Opseg:** S–M. **Trošak:** ~2–5 € modul + ~1–2 € step-up + ~1–2 € relej. **Rizik:** srednji (preglasno za
  zvučnik, šum iz step-upa, pucketanje pri prebacivanju, nema integracije s HA osim uključenja).

## 3. Usporedba

| | A: ESP32 umjesto S3 | B: drugi ESP32 + mux | C: gotov modul | D: Wi-Fi (Sendspin) | E: XY-P15W |
| --- | --- | --- | --- | --- | --- |
| Pravi BT zvučnik | da | da | da | ne | da |
| Novi hardver | nova ploča | stari ESP32 + 74LVC157 | modul (+ ADC/pojačalo) | ništa | modul + step-up + relej |
| Limit 60 % / stop SD | da, YAML | da, YAML na oba | teško | da | ne (samo uklj./isklj.) |
| HA integracija | puna | puna (2 uređaja) | nikakva | puna | samo napajanje |
| Rizik | visok (RAM, rušenja) | srednji | srednji (šum) | nizak | srednji (preglasno, šum) |
| Opseg / trošak | M–L / 8–12 € | M / 0–5 € | S–M / 3–40 € | S–M / 0 € | S–M / 4–9 € |

## 4. Preporuka

1. Ne mijenjati plan v5: S3 ostaje za SD i Wi-Fi, i to je najsigurnija platforma za MP3 + `speaker` media player.
2. Ako „s mobitela“ znači „ja kod kuće“, prvo isprobati **D (Sendspin/Music Assistant)**. Bez hardvera je.
3. Ako treba pravi Bluetooth (gosti, bez aplikacije), ide **B**. Prvo prototip: stari ESP32 + `a2dp_sink` +
   samostalni MAX98357A, provjeriti stabilnost kroz cijelu noć, pa tek onda mux i povezivanje sa S3. Time A2DP ne
   ugrožava stabilnost glavnog uređaja, a stari ESP32 dobiva novu namjenu.
4. A je opravdan samo ako mora biti jedna ploča. Tada najprije testirati RAM (`debug:` heap) s Wi-Fi + BT + SD + MP3.

## 5. Otvorena pitanja za Nikolu

- Tko bi se spajao: samo ti (Wi-Fi rješenje dovoljno) ili gosti/djeca bez HA aplikacije (treba BT)?
- Prednost: smije li spajanje mobitela prekinuti SD zvuk usred noći, ili BT radi samo kad SD ne svira?
- Treba li BT biti stalno uključen ili samo na zahtjev (prekidač u HA, PIN/potvrda uparivanja)?
- Smije li stari `sleepy-master` ESP32 nakon migracije postati BT prijemnik? Ima li mjesta u kućištu za drugu pločicu i mux?
- Vrijedi li i za BT ograničenje glasnoće od 60 %?
- Koja revizija ploče (GPIO38/48 za LED), da se potvrde dva slobodna GPIO-a za mux i status?

## Izvori

- Espressif, ESP-IDF Bluetooth Overview (ESP32-S3, v5.2.1): https://docs.espressif.com/projects/esp-idf/en/v5.2.1/esp32s3/api-guides/bluetooth.html
- Espressif, ESP-ADF Bluetooth Audio (tablica čipova, „ESP32-S3 supports Bluetooth LE only“): https://docs.espressif.com/projects/esp-adf/en/latest/solution-center/bluetooth-audio.html
- Espressif ESP-FAQ, Bluetooth LE & Bluetooth: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/ble-bt.html
- Espressif, ESP-BLE-AUDIO (ESP32-S31, preview, v6.1): https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32s31/api-reference/bluetooth/esp-ble-audio.html
- Espressif, `esp_bt_audio` komponenta: https://components.espressif.com/components/espressif/esp_bt_audio/versions/1.2.0/readme
- ESP-IDF primjer `a2dp_sink` (samo ESP32): https://github.com/espressif/esp-idf/tree/master/examples/bluetooth/bluedroid/classic_bt/a2dp_sink
- ESPHome, Speaker Source Media Player (ESP-IDF, upozorenje o BT + audio): https://esphome.io/components/media_player/speaker_source/
- ESPHome, Sendspin Media Source: https://esphome.io/components/media_source/sendspin/
- PxPert/a2dp_sink (ESPHome vanjska komponenta, samo klasični ESP32): https://github.com/PxPert/a2dp_sink
- HA forum, „ESPHome based Hi-Fi player – with Sendspin & A2DP“ (14. 8. 2026., S3 ne radi): https://community.home-assistant.io/t/esphome-based-hi-fi-player-with-sendspin-a2dp-bluetooth-support/1021180
- pschatzmann/ESP32-A2DP: https://github.com/pschatzmann/ESP32-A2DP (issue #420 o S3: https://github.com/pschatzmann/ESP32-A2DP/issues/420)
- arduino-esp32 #8023 (BluetoothSerial samo na ESP32): https://github.com/espressif/arduino-esp32/issues/8023
- Apple Developer Forums, iOS i LC3: https://developer.apple.com/forums/thread/829759
- Adafruit, MAX98357A pinout (samo digitalni ulaz): https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts
- done.land, XY-P15W (15W) (TPA3110 + JL AC23C0, 8–24 V, kotačić): https://done.land/components/audio/amplifier/bluetooth/xy-p15w(15w)/
- ElectroPeak, XY-P15W (snaga po naponu/impedanciji, zaštite): https://electropeak.com/xy-p15w-10w-15w-20w-stereo-bluetooth-power-amplifier-board
- easyelecmodule, XY-P15W (plava LED, kotačić, 4 Ω samo 8–12 V): https://easyelecmodule.com/xy-p15w/
- FlyRobo, XY-P15W (BT 5.0, 50 × 33 mm, cijena): https://www.flyrobo.in/xy-p15w-stereo-bluetooth-5.0-power-amplifier-board

## Dopuna (18. 11. 2026.)

- **ESP32-C6 ne dolazi u obzir:** ima samo Bluetooth LE, bez Bluetooth Classica, pa nema A2DP prijemnika (isto kao S3). LE Audio za primanje zvuka ESP-IDF na C6 ne podržava, a ni većina mobitela ga ne šalje.
- **Nikolina pločica „ESP32 Development Board, Type-C, CH340C“ s modulom ESP-WROOM-32** je originalni ESP32: ima Bluetooth Classic, 520 KB unutarnjeg RAM-a, bez PSRAM-a (obično 4 MB flasha). Dovoljna je za opciju B (A2DP prijemnik → I2S), PSRAM za to ne treba. Točne podatke potvrditi s `esptool chip_id` / `flash_id` kad se spoji.
