"""madVR Envy setup flow."""

import logging
from typing import Any

from ucapi import RequestUserInput
from ucapi_framework import BaseSetupFlow

from uc_intg_madvr import const
from uc_intg_madvr.config import MadVRConfig
from uc_intg_madvr.device import MadVRDevice

_LOG = logging.getLogger(__name__)

POLLING_MODES = ("enabled", "on_demand", "disabled")


class MadVRSetupFlow(BaseSetupFlow[MadVRConfig]):
    def get_manual_entry_form(
        self, error: str = "", values: dict[str, Any] | None = None
    ) -> RequestUserInput:
        existing = self.selected_config_entry
        if values is None:
            values = {
                "host": existing.host if existing else "",
                "port": existing.port if existing else const.DEFAULT_PORT,
                "name": existing.name if existing else "madVR Envy",
                "polling_mode": existing.polling_mode if existing else "enabled",
                "polling_interval": existing.polling_interval if existing else const.DEFAULT_POLL_INTERVAL,
            }
        settings: list[dict[str, Any]] = []
        if error:
            settings.append({
                "id": "error",
                "label": {"en": "Problem"},
                "field": {"label": {"value": {"en": error}}},
            })
        settings += [
            {"id": "host", "label": {"en": "IP Address"}, "field": {"text": {"value": values["host"]}}},
            {"id": "port", "label": {"en": "Port"}, "field": {"number": {"value": values["port"]}}},
            {"id": "name", "label": {"en": "Device Name"}, "field": {"text": {"value": values["name"]}}},
            {
                "id": "polling_mode",
                "label": {"en": "Polling Mode"},
                "field": {
                    "dropdown": {
                        "value": values["polling_mode"],
                        "items": [
                            {"id": "enabled", "label": {"en": "Enabled (polls at interval)"}},
                            {"id": "on_demand", "label": {"en": "On-demand (only when viewing)"}},
                            {"id": "disabled", "label": {"en": "Disabled (saves battery)"}},
                        ],
                    }
                },
            },
            {
                "id": "polling_info",
                "label": {"en": ""},
                "field": {"label": {"value": {"en": (
                    "Polling is used for data not available via push notifications (currently temperature "
                    "sensors only). Disabling polling improves battery life. On-demand fetches data only "
                    "when actively viewing the sensor."
                )}}},
            },
            {
                "id": "polling_interval",
                "label": {"en": "Polling Interval (seconds)"},
                "field": {"number": {"value": values["polling_interval"], "min": const.MIN_POLL_INTERVAL}},
            },
        ]
        return RequestUserInput({"en": "madVR Envy Connection"}, settings)

    async def query_device(self, input_values: dict[str, Any]) -> MadVRConfig | RequestUserInput:
        host = str(input_values.get("host") or "").strip()
        port_str = str(input_values.get("port") or const.DEFAULT_PORT).strip()
        name = str(input_values.get("name") or "").strip() or "madVR Envy"
        polling_mode = str(input_values.get("polling_mode") or "enabled")
        if polling_mode not in POLLING_MODES:
            polling_mode = "enabled"
        try:
            polling_interval = int(float(input_values.get("polling_interval") or const.DEFAULT_POLL_INTERVAL))
        except (ValueError, TypeError):
            polling_interval = const.DEFAULT_POLL_INTERVAL
        polling_interval = max(polling_interval, const.MIN_POLL_INTERVAL)
        values = {
            "host": host,
            "port": port_str,
            "name": name,
            "polling_mode": polling_mode,
            "polling_interval": polling_interval,
        }

        if not host:
            return self.get_manual_entry_form("Enter the Envy IP address.", values)

        try:
            port = int(float(port_str))
            if not 1 <= port <= 65535:
                raise ValueError("port out of range")
        except (ValueError, TypeError):
            return self.get_manual_entry_form(
                f"The port {port_str} is not valid. The Envy uses port {const.DEFAULT_PORT}.", values
            )

        existing = self.selected_config_entry
        identifier = existing.identifier if existing else host.replace(".", "_")
        config = MadVRConfig(
            identifier=identifier,
            name=name,
            host=host,
            port=port,
            mac_address=existing.mac_address if existing and existing.host == host else "",
            polling_mode=polling_mode,
            polling_interval=polling_interval,
        )

        test_device = MadVRDevice(config)
        try:
            result = await test_device.send_command(const.CMD_HEARTBEAT)
            if not result["success"]:
                _LOG.error("Setup connection test failed: %s", result.get("error"))
                return self.get_manual_entry_form(
                    f"No connection to the Envy at {host}:{port}. It must be powered on (not in standby) "
                    "during setup. Check the IP address, and that the Remote and the Envy are on the same network.",
                    values,
                )
            await test_device.fetch_mac_address()
        except Exception as err:  # pylint: disable=broad-exception-caught
            _LOG.error("Setup connection test failed: %s", err, exc_info=True)
            return self.get_manual_entry_form(f"Setup failed: {err}", values)
        finally:
            try:
                await test_device.disconnect()
            except Exception:  # pylint: disable=broad-exception-caught
                pass

        if not config.mac_address:
            _LOG.warning("Could not fetch the MAC address, Wake-on-LAN may not work")
        return config
