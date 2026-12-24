"""Pydantic request schemas for the EnerStay AI FastAPI layer."""

from typing import Literal
from pydantic import BaseModel, Field


class SimulationControlRequest(BaseModel):
    action: Literal["start", "pause", "resume", "stop", "reset", "step"]


class SimulationConfigRequest(BaseModel):
    use_default_hotel: bool = True
    num_guest_rooms: int = Field(default=3, ge=1, le=100)
    sampling_interval_seconds: int = Field(default=60, ge=1, le=3600)
    simulation_speed: float = Field(default=1.0, ge=0.5, le=10.0)
    tariff_inr_per_kwh: float = Field(default=9.0, ge=0.0, le=100.0)
    enable_automation: bool = True
    vacancy_delay_seconds: int = Field(default=300, ge=0, le=3600)
    recovery_delay_seconds: int = Field(default=120, ge=0, le=3600)
    min_ac_restart_seconds: int = Field(default=180, ge=0, le=3600)


class OccupancyRequest(BaseModel):
    occupied: bool


class RoomOperationalRequest(BaseModel):
    stay_status: Literal["CHECKED_IN", "CHECKED_OUT"] | None = None
    rfid_card_status: Literal["INSERTED", "REMOVED"] | None = None
    door_status: Literal["CLOSED", "OPEN"] | None = None
    presence_status: Literal["DETECTED", "CLEAR", "STALE", "UNAVAILABLE"] | None = None
    operational_mode: Literal["NORMAL", "HOUSEKEEPING", "MAINTENANCE"] | None = None


class OverrideRequest(BaseModel):
    manual_override: bool


class ApplianceControlRequest(BaseModel):
    turn_on: bool


class FaultInjectionRequest(BaseModel):
    room_id: str = Field(min_length=1)
    appliance_id: str | None = None
    scenario: Literal[
        "OVERVOLTAGE",
        "UNDERVOLTAGE",
        "OVERCURRENT",
        "EXCESSIVE_POWER",
        "COMBINED_FAULT",
    ]
    duration_steps: int = Field(default=3, ge=1, le=20)


class PredefinedScenarioRequest(BaseModel):
    scenario: str = Field(min_length=1)


class SavingsCompareRequest(BaseModel):
    duration_minutes: int = Field(default=60, ge=10, le=1440)


class SavingsProjectionRequest(BaseModel):
    num_rooms: int = Field(default=100, ge=1, le=1000)
    avoided_power_w_per_room: float = Field(default=700.0, ge=0.0, le=10000.0)
    hours_per_day: float = Field(default=4.0, ge=0.0, le=24.0)
    days_per_month: int = Field(default=30, ge=1, le=31)
    tariff_inr_per_kwh: float = Field(default=9.0, ge=0.0, le=100.0)


class WarmupRequest(BaseModel):
    steps: int = Field(default=20, ge=1, le=50)
