from __future__ import annotations

from dataclasses import asdict, dataclass

from fieldvoice.core.exceptions import DeviceError


@dataclass
class AudioDevice:
    index: int
    name: str
    host_api: str
    input_channels: int
    output_channels: int
    sample_rate: float

    def to_dict(self) -> dict:
        return asdict(self)


def list_devices() -> list[AudioDevice]:
    import sounddevice as sd

    apis = sd.query_hostapis()
    return [
        AudioDevice(
            i,
            d["name"],
            apis[d["hostapi"]]["name"],
            d["max_input_channels"],
            d["max_output_channels"],
            d["default_samplerate"],
        )
        for i, d in enumerate(sd.query_devices())
    ]


def resolve_device(name: str, host_api: str) -> AudioDevice:
    matches = [
        d
        for d in list_devices()
        if d.name == name and d.host_api == host_api and d.output_channels > 0
    ]
    if len(matches) != 1:
        raise DeviceError("Output mapping absent or ambiguous; verify device names and Host API")
    return matches[0]
