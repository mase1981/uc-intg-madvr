"""Status display media player for the madVR Envy."""

import logging
from typing import Any

from ucapi import StatusCodes
from ucapi.media_player import Attributes, Commands, DeviceClasses, Features, States
from ucapi_framework import MediaPlayerEntity

from uc_intg_madvr import const
from uc_intg_madvr.config import MadVRConfig
from uc_intg_madvr.device import MadVRDevice, PowerState

_LOG = logging.getLogger(__name__)

_STATE_MAP = {
    PowerState.ON: States.ON,
    PowerState.STANDBY: States.OFF,
    PowerState.OFF: States.OFF,
    PowerState.UNKNOWN: States.UNKNOWN,
}


class MadVRMediaPlayer(MediaPlayerEntity):

    def __init__(self, config: MadVRConfig, device: MadVRDevice):
        self._device = device
        super().__init__(
            f"media_player.{config.identifier}",
            f"{config.name} Status",
            [Features.ON_OFF],
            {
                Attributes.STATE: States.UNAVAILABLE,
                Attributes.MEDIA_TITLE: "Initializing...",
                Attributes.MEDIA_ARTIST: "",
                Attributes.MEDIA_ALBUM: "",
            },
            device_class=DeviceClasses.RECEIVER,
            cmd_handler=self.command_handler,
        )
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        self.update({
            Attributes.STATE: _STATE_MAP.get(self._device.state, States.UNKNOWN),
            Attributes.MEDIA_TITLE: self._device.signal_info,
        })

    async def command_handler(
        self, entity: Any, cmd_id: str, params: dict[str, Any] | None
    ) -> StatusCodes:
        _LOG.info("Media player command: %s", cmd_id)
        try:
            if cmd_id == Commands.ON:
                result = await self._device.send_command(const.CMD_STANDBY, power_intent="on")
            elif cmd_id == Commands.OFF:
                # Standby wakes faster than PowerOff; full PowerOff is on the remote's Power page.
                result = await self._device.send_command(const.CMD_STANDBY, power_intent="off")
            else:
                _LOG.debug("Ignoring unsupported command: %s", cmd_id)
                return StatusCodes.OK
            return StatusCodes.OK if result["success"] else StatusCodes.SERVER_ERROR
        except Exception as err:  # pylint: disable=broad-exception-caught
            _LOG.error("Command failed: %s", err)
            return StatusCodes.SERVER_ERROR


def create_media_player(config: MadVRConfig, device: MadVRDevice) -> list[MadVRMediaPlayer]:
    return [MadVRMediaPlayer(config, device)]
