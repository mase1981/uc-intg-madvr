"""madVR Envy integration driver."""

import logging

from ucapi_framework import BaseIntegrationDriver

from uc_intg_madvr.aspect_select import create_selects
from uc_intg_madvr.config import MadVRConfig
from uc_intg_madvr.device import MadVRDevice
from uc_intg_madvr.media_player import create_media_player
from uc_intg_madvr.remote import create_remote
from uc_intg_madvr.sensor import create_sensors

_LOG = logging.getLogger(__name__)


class MadVRDriver(BaseIntegrationDriver[MadVRDevice, MadVRConfig]):
    def __init__(self) -> None:
        super().__init__(
            device_class=MadVRDevice,
            entity_classes=[create_media_player, create_remote, create_sensors, create_selects],
            driver_id="madvr",
            require_connection_before_registry=False,
        )

    async def on_subscribe_entities(self, entity_ids: list[str]) -> None:
        await super().on_subscribe_entities(entity_ids)
        queried: set[str] = set()
        for entity_id in entity_ids:
            if ".temp_" not in entity_id:
                continue
            device_id = self.device_from_entity_id(entity_id)
            device = self._device_instances.get(device_id) if device_id else None
            if device and device_id not in queried and device.device_config.polling_mode == "on_demand":
                queried.add(device_id)
                await device.query_on_demand()
