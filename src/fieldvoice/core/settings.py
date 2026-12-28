from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]
if not (ROOT / "config/default.yaml").is_file():
    ROOT = Path(__file__).resolve().parents[1] / "resources"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AppConfig(StrictModel):
    name: str = "FieldVoice"
    mode: Literal["full_mock", "software_demo", "hardware_demo"] = "full_mock"
    output_root: Path = Path("outputs")
    retain_content: bool = False


class NoiseReductionConfig(StrictModel):
    enabled: bool = False
    strength: float = Field(1.2, ge=0, le=3)
    minimum_gain: float = Field(0.2, ge=0.05, le=1)


class AudioConfig(StrictModel):
    microphone_name: str | None = None
    microphone_api: str = "Windows WASAPI"
    sample_rate: int = Field(16000, ge=8000, le=192000)
    channels: int = Field(1, ge=1, le=2)
    min_recording_seconds: float = Field(0.3, gt=0)
    max_recording_seconds: float = Field(30, gt=0, le=600)
    silence_rms: float = Field(0.003, ge=0, le=1)
    noise_reduction: NoiseReductionConfig = Field(default_factory=NoiseReductionConfig)

    @model_validator(mode="after")
    def bounds(self) -> AudioConfig:
        if self.min_recording_seconds >= self.max_recording_seconds:
            raise ValueError("Minimum recording length must be smaller than maximum")
        return self


class QueueConfig(StrictModel):
    max_input_size: int = Field(100, ge=1)
    max_output_size: int = Field(30, ge=1)
    max_concurrent_instructions: int = Field(3, ge=1)
    max_concurrent_stt: int = Field(1, ge=1)
    max_concurrent_translations: int = Field(3, ge=1)
    max_concurrent_tts: int = Field(3, ge=1)
    priority_enabled: bool = False


class TimeoutConfig(StrictModel):
    translation_seconds: float = Field(15, gt=0)
    tts_seconds: float = Field(15, gt=0)
    stt_seconds: float = Field(60, gt=0)
    playback_seconds: float = Field(60, gt=0)
    instruction_ttl_seconds: float = Field(120, gt=0)


class RetryConfig(StrictModel):
    max_attempts: int = Field(3, ge=1, le=10)
    initial_delay_seconds: float = Field(0.25, ge=0)


class SimulationConfig(StrictModel):
    playback_mode: Literal["instant", "timed"] = "timed"
    tone_seconds: float = Field(0.16, gt=0, le=10)
    delay_seconds: float = Field(0.02, ge=0)


class STTConfig(StrictModel):
    model: str = "base"
    device: Literal["cpu", "cuda", "auto"] = "cpu"
    allow_cpu_fallback: bool = False
    vad: bool = True
    local_files_only: bool = False
    use_terminology_hints: bool = True


class LanguageConfig(StrictModel):
    source: str = "ko"
    targets: list[str] = Field(default_factory=lambda: ["vi", "th", "ne"])
    voices: dict[str, str] = Field(default_factory=dict)
    rates: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def codes(self) -> LanguageConfig:
        if not self.targets or len(set(self.targets)) != len(self.targets):
            raise ValueError("Target languages must be nonempty and unique")
        if any(not re.fullmatch(r"[a-z]{2,3}", x) for x in [self.source, *self.targets]):
            raise ValueError("Use lowercase ISO language codes")
        if any(not re.fullmatch(r"[+-]\d+%", v) for v in self.rates.values()):
            raise ValueError("TTS rates must be signed percentages")
        return self


class DeviceConfig(StrictModel):
    device_id: str = Field(pattern=r"^[A-Za-z0-9_-]+$")
    display_name: str = Field(default="", max_length=80)
    language: str
    output_type: Literal["virtual", "real"] = "virtual"
    device_name: str | None = None
    host_api: str | None = None


class Settings(StrictModel):
    app: AppConfig = Field(default_factory=AppConfig)
    audio: AudioConfig = Field(default_factory=AudioConfig)
    queue: QueueConfig = Field(default_factory=QueueConfig)
    timeout: TimeoutConfig = Field(default_factory=TimeoutConfig)
    retry: RetryConfig = Field(default_factory=RetryConfig)
    simulation: SimulationConfig = Field(default_factory=SimulationConfig)
    stt: STTConfig = Field(default_factory=STTConfig)
    languages: LanguageConfig = Field(default_factory=LanguageConfig)
    devices: list[DeviceConfig] = Field(default_factory=list, max_length=64)

    @model_validator(mode="after")
    def mappings(self) -> Settings:
        if len({d.device_id for d in self.devices}) != len(self.devices):
            raise ValueError("Duplicate device IDs")
        identities = set()
        for d in self.devices:
            if d.language not in self.languages.targets:
                raise ValueError(f"Device language not configured: {d.language}")
            if d.output_type == "real":
                if not d.device_name or not d.host_api:
                    raise ValueError("Real devices require name and Host API")
                identity = (d.device_name, d.host_api)
                if identity in identities:
                    raise ValueError("Physical output cannot be assigned twice")
                identities.add(identity)
        if self.app.mode != "hardware_demo" and any(d.output_type == "real" for d in self.devices):
            raise ValueError("Real outputs require hardware_demo")
        if self.app.mode == "hardware_demo" and any(d.output_type != "real" for d in self.devices):
            raise ValueError("hardware_demo requires explicitly configured real outputs")
        return self


class Environment(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    openai_api_key: str = Field(default="", repr=False)
    fieldvoice_openai_vi_tts: bool = False
    translation_model: str = ""
    translation_reasoning_effort: (
        Literal["none", "low", "medium", "high", "xhigh", "max"] | None
    ) = None
    stt_model_size: str | None = None
    stt_device: str | None = None
    stt_allow_cpu_fallback: bool | None = None
    stt_local_files_only: bool | None = None
    app_mode: str | None = None


def merge(base: dict, override: dict) -> dict:
    result = dict(base)
    for key, value in override.items():
        result[key] = (
            merge(result[key], value)
            if (isinstance(value, dict) and isinstance(result.get(key), dict))
            else value
        )
    return result


def load_settings(path: Path | None = None, mode: str | None = None) -> Settings:
    data = yaml.safe_load((ROOT / "config/default.yaml").read_text(encoding="utf-8"))
    profile_mode = None
    if path:
        override = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(override, dict):
            raise ValueError("Configuration must be a YAML mapping")
        data = merge(data, override)
        profile_mode = override.get("app", {}).get("mode")
    env = Environment()
    if mode or profile_mode or env.app_mode:
        data["app"]["mode"] = mode or profile_mode or env.app_mode
    for attr, key in [
        ("stt_model_size", "model"),
        ("stt_device", "device"),
        ("stt_allow_cpu_fallback", "allow_cpu_fallback"),
        ("stt_local_files_only", "local_files_only"),
    ]:
        value = getattr(env, attr)
        if value is not None:
            data["stt"][key] = value
    return Settings.model_validate(data)
