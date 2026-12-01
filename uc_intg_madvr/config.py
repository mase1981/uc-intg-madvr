"""Configuration for the madVR Envy integration."""

import json
import logging
import os
import tempfile
from dataclasses import dataclass
from typing import Any

from ucapi_framework import BaseConfigManager

from uc_intg_madvr import const

_LOG = logging.getLogger(__name__)

_CONFIG_FILENAME = "config.json"
_LEGACY_FILENAME = "madvr_config.json"


@dataclass
class MadVRConfig:
    identifier: str = ""
    name: str = "madVR Envy"
    host: str = ""
    port: int = const.DEFAULT_PORT
    mac_address: str = ""
    polling_mode: str = "enabled"
    polling_interval: int = const.DEFAULT_POLL_INTERVAL


class MadVRConfigManager(BaseConfigManager[MadVRConfig]):
    def deserialize_device(self, data: Any) -> MadVRConfig | None:
        if not isinstance(data, dict) or not data.get("identifier"):
            return None
        return self.deserialize_device_auto(data, MadVRConfig)


def migrate_legacy_config(config_dir: str, legacy_dirs: tuple[str, ...] = ()) -> bool:
    """Convert the pre-framework madvr_config.json into the framework config.json."""
    new_path = os.path.join(config_dir, _CONFIG_FILENAME)
    if os.path.exists(new_path):
        return False
    legacy_path = next(
        (
            os.path.join(directory, _LEGACY_FILENAME)
            for directory in (config_dir, *legacy_dirs)
            if directory and os.path.exists(os.path.join(directory, _LEGACY_FILENAME))
        ),
        None,
    )
    if legacy_path is None:
        return False

    try:
        with open(legacy_path, "r", encoding="utf-8") as file:
            old = json.load(file)
    except (OSError, ValueError) as err:
        _LOG.error("Cannot read legacy configuration: %s", err)
        return False
    if not isinstance(old, dict) or not old.get("host"):
        return False

    host = str(old["host"])
    device = {
        "identifier": str(old.get("device_id") or host.replace(".", "_")),
        "name": old.get("name") or "madVR Envy",
        "host": host,
        "port": old.get("port") or const.DEFAULT_PORT,
        "mac_address": old.get("mac_address") or "",
        "polling_mode": old.get("polling_mode") or "enabled",
        "polling_interval": old.get("polling_interval") or const.DEFAULT_POLL_INTERVAL,
    }
    try:
        os.makedirs(config_dir, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=config_dir, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump([device], file, ensure_ascii=False)
        os.replace(tmp_path, new_path)
        os.replace(legacy_path, f"{legacy_path}.bak")
    except OSError as err:
        _LOG.error("Cannot migrate configuration file: %s", err)
        return False

    _LOG.info("Migrated legacy configuration for %s", host)
    return True
