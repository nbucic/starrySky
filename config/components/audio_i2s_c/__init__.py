"""Phase 3 path C test: plays MP3 files from the SD card with ESP32-audioI2S (GPL-3.0).

Arduino framework only. The library brings its own I2S output, decoders and SD_MMC access,
so this component replaces i2s_audio, speaker, media_player and sd_mmc_card in the test YAML.
"""

import esphome.codegen as cg
from esphome.components import esp32
from esphome.components.esp32.const import KEY_ARDUINO_LIBRARIES
import esphome.config_validation as cv
from esphome.const import CONF_ID, KEY_ESP32
from esphome.core import CORE
from esphome import pins

DEPENDENCIES = ["esp32", "psram"]

AUDIO_I2S_REPO = "https://github.com/schreibfaul1/ESP32-audioI2S.git#3.4.7"

CONF_BCLK_PIN = "bclk_pin"
CONF_LRCLK_PIN = "lrclk_pin"
CONF_DOUT_PIN = "dout_pin"
CONF_SD_CLK_PIN = "sd_clk_pin"
CONF_SD_CMD_PIN = "sd_cmd_pin"
CONF_SD_D0_PIN = "sd_d0_pin"
CONF_SD_D3_PIN = "sd_d3_pin"

audio_i2s_c_ns = cg.esphome_ns.namespace("audio_i2s_c")
AudioI2SC = audio_i2s_c_ns.class_("AudioI2SC", cg.Component)

CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(AudioI2SC),
            cv.Required(CONF_BCLK_PIN): pins.internal_gpio_output_pin_number,
            cv.Required(CONF_LRCLK_PIN): pins.internal_gpio_output_pin_number,
            cv.Required(CONF_DOUT_PIN): pins.internal_gpio_output_pin_number,
            cv.Required(CONF_SD_CLK_PIN): pins.internal_gpio_output_pin_number,
            cv.Required(CONF_SD_CMD_PIN): pins.internal_gpio_output_pin_number,
            cv.Required(CONF_SD_D0_PIN): pins.internal_gpio_output_pin_number,
            cv.Required(CONF_SD_D3_PIN): pins.internal_gpio_output_pin_number,
        }
    ).extend(cv.COMPONENT_SCHEMA),
    cv.only_with_arduino,
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(
        var.set_pins(
            config[CONF_BCLK_PIN],
            config[CONF_LRCLK_PIN],
            config[CONF_DOUT_PIN],
            config[CONF_SD_CLK_PIN],
            config[CONF_SD_CMD_PIN],
            config[CONF_SD_D0_PIN],
            config[CONF_SD_D3_PIN],
        )
    )

    # Arduino libraries that Audio.h includes; ESPHome disables them unless added.
    for lib in ("FS", "SD_MMC", "SD", "SPI", "FFat", "WiFi", "Network", "NetworkClientSecure"):
        cg.add_library(lib, None)
    cg.add_library("ESP32-audioI2S", None, AUDIO_I2S_REPO)

    # IDF components ESPHome leaves out of Arduino builds but the library needs.
    for name in ("fatfs", "sdmmc", "wear_levelling"):
        esp32.include_builtin_idf_component(name)
    # esp-dsp ships with arduino-esp32 but is stubbed; register it as needed by this "library".
    esp32.ARDUINO_LIBRARY_IDF_COMPONENTS["ESP32-audioI2S"] = ("espressif__esp-dsp",)
    CORE.data[KEY_ESP32][KEY_ARDUINO_LIBRARIES].add("ESP32-audioI2S")
    # Listed as a project component so the converted library sees esp_dsp.h
    # (same version arduino-esp32 3.3.x pulls in).
    esp32.add_idf_component(name="espressif/esp-dsp", ref="1.8.2")
    # The library reads PlatformIO's Arduino log level macro; 1 = errors only.
    cg.add_build_flag("-DCORE_DEBUG_LEVEL=1")
