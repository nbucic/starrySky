import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import CONF_ID

from ..sd_file_server import SDFileServer

DEPENDENCIES = ["sd_mmc_card"]

CONF_PATH = "path"
CONF_NONE_OPTION = "none_option"
CONF_FILE_SERVER_ID = "file_server_id"
CONF_REBOOT_ON_CHANGE = "reboot_on_change"

sound_select_ns = cg.esphome_ns.namespace("sound_select")
SoundSelect = sound_select_ns.class_("SoundSelect", select.Select, cg.Component)

CONFIG_SCHEMA = (
    select.select_schema(SoundSelect, icon="mdi:music")
    .extend(
        {
            # Folder that holds the sounds (the card is mounted at /sdcard); subfolders are ignored.
            cv.Optional(CONF_PATH, default="/sdcard"): cv.string,
            # First option; selecting it stops playback.
            cv.Optional(CONF_NONE_OPTION, default="Choose soundscape"): cv.string,
            # Rescan after a file is uploaded or deleted through /file.
            cv.Optional(CONF_FILE_SERVER_ID): cv.use_id(SDFileServer),
            # Restart when a rescan changes the list and nothing plays, so Home Assistant sees the new options.
            cv.Optional(CONF_REBOOT_ON_CHANGE, default=True): cv.boolean,
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await select.new_select(config, options=[])
    await cg.register_component(var, config)
    cg.add(var.set_path(config[CONF_PATH]))
    cg.add(var.set_none_option(config[CONF_NONE_OPTION]))
    cg.add(var.set_reboot_on_change(config[CONF_REBOOT_ON_CHANGE]))
    if CONF_FILE_SERVER_ID in config:
        server = await cg.get_variable(config[CONF_FILE_SERVER_ID])
        cg.add(server.add_on_change_callback(cg.RawExpression(f"[]() {{ {config[CONF_ID]}->request_rescan(); }}")))
