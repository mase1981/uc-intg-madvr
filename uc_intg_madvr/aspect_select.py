"""Aspect ratio mode select for the madVR Envy."""

import logging
from typing import Any

from ucapi import StatusCodes
from ucapi.select import Attributes, Commands, States
from ucapi_framework import SelectEntity

from uc_intg_madvr import const
from uc_intg_madvr.config import MadVRConfig
from uc_intg_madvr.device import MadVRDevice, PowerState

_LOG = logging.getLogger(__name__)

ASPECT_RATIO_OPTIONS = [
    "Auto",
    "Hold",
    "4:3",
    "16:9",
    "1.85:1",
    "2.00:1",
    "2.35:1",
    "2.40:1",
    "2.55:1",
    "2.76:1",
]


class MadVRAspectRatioSelect(SelectEntity):
    ASPECT_RATIO_OPTIONS = ASPECT_RATIO_OPTIONS

    def __init__(self, config: MadVRConfig, device: MadVRDevice):
        self._device = device
        super().__init__(
            f"select.{config.identifier}.aspect_ratio_mode",
            f"{config.name} Aspect Mode",
            {
                Attributes.STATE: States.UNKNOWN,
                Attributes.OPTIONS: ASPECT_RATIO_OPTIONS,
                Attributes.CURRENT_OPTION: "",
            },
            cmd_handler=self.handle_command,
        )
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        if self._device.state != PowerState.ON:
            self.update({Attributes.STATE: States.UNAVAILABLE})
            return
        self.update({
            Attributes.STATE: States.ON,
            Attributes.OPTIONS: ASPECT_RATIO_OPTIONS,
            Attributes.CURRENT_OPTION: self._device.aspect_ratio_mode,
        })

    async def handle_command(
        self, entity: Any, command: str, params: dict[str, Any] | None = None
    ) -> StatusCodes:
        _LOG.info("Aspect ratio select command: %s, params: %s", command, params)
        try:
            current = self._device.aspect_ratio_mode
            index = ASPECT_RATIO_OPTIONS.index(current) if current in ASPECT_RATIO_OPTIONS else 0
            if command == Commands.SELECT_OPTION:
                mode = (params or {}).get("option")
            elif command == Commands.SELECT_NEXT:
                mode = ASPECT_RATIO_OPTIONS[(index + 1) % len(ASPECT_RATIO_OPTIONS)]
            elif command == Commands.SELECT_PREVIOUS:
                mode = ASPECT_RATIO_OPTIONS[(index - 1) % len(ASPECT_RATIO_OPTIONS)]
            elif command == Commands.SELECT_FIRST:
                mode = ASPECT_RATIO_OPTIONS[0]
            elif command == Commands.SELECT_LAST:
                mode = ASPECT_RATIO_OPTIONS[-1]
            else:
                _LOG.warning("Unsupported command: %s", command)
                return StatusCodes.BAD_REQUEST
            return await self._select_aspect_mode(mode)
        except Exception as err:  # pylint: disable=broad-exception-caught
            _LOG.error("Error executing command %s: %s", command, err, exc_info=True)
            return StatusCodes.SERVER_ERROR

    async def _select_aspect_mode(self, mode: str | None) -> StatusCodes:
        if not mode or mode not in ASPECT_RATIO_OPTIONS:
            _LOG.error("Invalid aspect ratio mode: %s", mode)
            return StatusCodes.BAD_REQUEST

        result = await self._device.send_command(f"{const.CMD_SET_ASPECT_RATIO_MODE} {mode}")
        if result["success"]:
            self._device.set_aspect_ratio_mode(mode)
            return StatusCodes.OK
        _LOG.error("Failed to set aspect ratio mode: %s", result.get("error"))
        return StatusCodes.SERVER_ERROR


def create_selects(config: MadVRConfig, device: MadVRDevice) -> list[MadVRAspectRatioSelect]:
    return [MadVRAspectRatioSelect(config, device)]
