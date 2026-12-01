"""madVR Envy sensors."""

from ucapi.sensor import Attributes, DeviceClasses, States
from ucapi_framework import SensorEntity

from uc_intg_madvr.config import MadVRConfig
from uc_intg_madvr.device import MadVRDevice, PowerState

TEMPERATURES = ["GPU", "HDMI", "CPU", "Mainboard"]


class _EnvySensor(SensorEntity):
    def __init__(self, device: MadVRDevice, entity_id: str, name: str, attributes: dict, **kwargs):
        self._device = device
        super().__init__(entity_id, name, [], attributes, **kwargs)
        self.subscribe_to_device(device)

    def _value(self):
        raise NotImplementedError

    async def sync_state(self) -> None:
        if self._device.state != PowerState.ON:
            self.update({Attributes.STATE: States.UNAVAILABLE})
            return
        self.update(self._attributes())

    def _attributes(self) -> dict:
        return {Attributes.STATE: States.ON, Attributes.VALUE: self._value()}


class MadVRSignalSensor(_EnvySensor):
    def __init__(self, config: MadVRConfig, device: MadVRDevice):
        super().__init__(
            device, f"sensor.{config.identifier}.signal", f"{config.name} Signal",
            {Attributes.STATE: States.UNKNOWN, Attributes.VALUE: ""},
            device_class=DeviceClasses.CUSTOM, options={"custom_unit": ""},
        )

    def _value(self):
        return self._device.signal_info


class MadVRAspectRatioSensor(_EnvySensor):
    def __init__(self, config: MadVRConfig, device: MadVRDevice):
        super().__init__(
            device, f"sensor.{config.identifier}.aspect_ratio", f"{config.name} Aspect Ratio",
            {Attributes.STATE: States.UNKNOWN, Attributes.VALUE: ""},
            device_class=DeviceClasses.CUSTOM, options={"custom_unit": ""},
        )

    def _value(self):
        return self._device.aspect_ratio


class MadVRMaskingRatioSensor(_EnvySensor):
    def __init__(self, config: MadVRConfig, device: MadVRDevice):
        super().__init__(
            device, f"sensor.{config.identifier}.masking_ratio", f"{config.name} Masking Ratio",
            {Attributes.STATE: States.UNKNOWN, Attributes.VALUE: ""},
            device_class=DeviceClasses.CUSTOM, options={"custom_unit": ""},
        )

    def _value(self):
        return self._device.masking_ratio


class MadVROutgoingSignalSensor(_EnvySensor):
    def __init__(self, config: MadVRConfig, device: MadVRDevice):
        super().__init__(
            device, f"sensor.{config.identifier}.outgoing_signal", f"{config.name} Outgoing Signal",
            {Attributes.STATE: States.UNKNOWN, Attributes.VALUE: ""},
            device_class=DeviceClasses.CUSTOM, options={"custom_unit": ""},
        )

    def _attributes(self) -> dict:
        value = self._device.outgoing_signal
        if not value:
            return {Attributes.STATE: States.UNKNOWN, Attributes.VALUE: ""}
        return {Attributes.STATE: States.ON, Attributes.VALUE: value}


class MadVRTemperatureSensor(_EnvySensor):
    def __init__(self, config: MadVRConfig, device: MadVRDevice, temp_index: int, temp_name: str):
        self._index = temp_index
        super().__init__(
            device, f"sensor.{config.identifier}.temp_{temp_name.lower()}", f"{config.name} {temp_name} Temp",
            {Attributes.STATE: States.UNKNOWN, Attributes.VALUE: 0, Attributes.UNIT: "°C"},
            device_class=DeviceClasses.TEMPERATURE, options={"native_unit": "°C", "decimals": 0},
        )

    def _attributes(self) -> dict:
        return {
            Attributes.STATE: States.ON,
            Attributes.VALUE: self._device.temperatures[self._index],
            Attributes.UNIT: "°C",
        }


def create_sensors(config: MadVRConfig, device: MadVRDevice) -> list[SensorEntity]:
    return [
        MadVRSignalSensor(config, device),
        *[MadVRTemperatureSensor(config, device, index, name) for index, name in enumerate(TEMPERATURES)],
        MadVRAspectRatioSensor(config, device),
        MadVRMaskingRatioSensor(config, device),
        MadVROutgoingSignalSensor(config, device),
    ]
