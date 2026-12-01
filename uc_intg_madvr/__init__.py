"""madVR Envy integration for Unfolded Circle Remote Two/3."""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path


def _find_driver_json() -> str:
    candidates = [
        Path(getattr(sys, "_MEIPASS", "")) / "driver.json" if getattr(sys, "frozen", False) else None,
        Path(__file__).resolve().parent.parent / "driver.json",
        Path(sys.executable).resolve().parent.parent / "driver.json",
        Path.cwd() / "driver.json",
    ]
    for path in candidates:
        if path is not None and path.is_file():
            return str(path)
    return str(Path(__file__).resolve().parent.parent / "driver.json")


DRIVER_JSON = _find_driver_json()

try:
    with open(DRIVER_JSON, "r", encoding="utf-8") as f:
        __version__ = json.load(f).get("version", "0.0.0")
except (FileNotFoundError, json.JSONDecodeError):
    __version__ = "0.0.0"

__all__ = ["__version__", "main"]

_LOG = logging.getLogger(__name__)


async def main() -> None:
    from ucapi import DeviceStates
    from ucapi_framework import get_config_path

    from uc_intg_madvr.config import MadVRConfig, MadVRConfigManager, migrate_legacy_config
    from uc_intg_madvr.driver import MadVRDriver
    from uc_intg_madvr.setup_flow import MadVRSetupFlow

    level = os.getenv("UC_LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, level, logging.INFO)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)-28s | %(message)s",
    )
    for name in ("ucapi.api", "ucapi.entities", "ucapi.entity"):
        logging.getLogger(name).setLevel(log_level)
    logging.getLogger("websockets").setLevel(logging.WARNING)
    logging.getLogger("websockets.server").setLevel(logging.CRITICAL)

    _LOG.info("Starting madVR Envy integration v%s", __version__)

    driver = MadVRDriver()
    config_path = get_config_path(driver.api.config_dir_path or "")
    migrate_legacy_config(config_path, (os.getenv("HOME") or "", "./"))
    config_manager = MadVRConfigManager(
        config_path,
        add_handler=driver.on_device_added,
        remove_handler=driver.on_device_removed,
        config_class=MadVRConfig,
    )
    driver.config_manager = config_manager

    setup_handler = MadVRSetupFlow.create_handler(driver)
    await driver.api.init(DRIVER_JSON, setup_handler)
    await driver.register_all_device_instances(connect=True)

    device_count = len(list(config_manager.all()))
    await driver.api.set_device_state(
        DeviceStates.CONNECTED if device_count > 0 else DeviceStates.DISCONNECTED
    )
    _LOG.info("madVR Envy integration started - %d device(s) configured", device_count)
    await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
