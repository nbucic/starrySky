"""Media source that plays MP3 files from the SD card (phase 3, path B).

URIs look like "sd://Fire Cracking.mp3"; the path is relative to the card's mount point.
"""

import esphome.codegen as cg
from esphome.components import audio, media_source
import esphome.config_validation as cv
from esphome.const import CONF_ID
from esphome.types import ConfigType

AUTO_LOAD = ["audio"]
DEPENDENCIES = ["sd_mmc_card"]

CONF_MOUNT_POINT = "mount_point"

sd_audio_ns = cg.esphome_ns.namespace("sd_audio")
SdAudioMediaSource = sd_audio_ns.class_(
    "SdAudioMediaSource", cg.Component, media_source.MediaSource
)


def _request_mp3(config: ConfigType) -> ConfigType:
    audio.request_mp3_support()
    return config


CONFIG_SCHEMA = cv.All(
    media_source.media_source_schema(SdAudioMediaSource)
    .extend(
        {
            # sd_mmc_card mounts the card here (MOUNT_POINT in sd_mmc_card_esp_idf.cpp).
            cv.Optional(CONF_MOUNT_POINT, default="/sdcard"): cv.string_strict,
        }
    )
    .extend(cv.COMPONENT_SCHEMA),
    cv.only_on_esp32,
    _request_mp3,
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await media_source.register_media_source(var, config)
    cg.add(var.set_mount_point(config[CONF_MOUNT_POINT]))
