from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

CURRENT_SCHEMA_VERSION = "1.0.0"


class OrbitType(str, Enum):
    LEO = "LEO"
    MEO = "MEO"


class ChannelModelType(str, Enum):
    AWGN = "AWGN"
    ITU_R_P618 = "ITU-R_P618"
    ITU_R_P681 = "ITU-R_P681"
    RICIAN_NTN = "3GPP_NTN_RICIAN"


class GroundUserConfig(BaseModel):
    user_id: str = Field(..., description="Yer kullanıcısı kimliği")
    latitude_deg: float = Field(..., ge=-90.0, le=90.0)
    longitude_deg: float = Field(..., ge=-180.0, le=180.0)
    altitude_m: float = Field(default=0.0, ge=0.0)
    min_elevation_deg: float = Field(default=10.0, ge=0.0, le=90.0)


class ConstellationConfig(BaseModel):
    orbit_type: OrbitType = OrbitType.LEO
    altitude_km: float = Field(default=600.0, gt=150.0, le=35786.0)
    inclination_deg: float = Field(default=53.0, ge=0.0, le=180.0)
    num_planes: int = Field(default=6, ge=1, le=72)
    sats_per_plane: int = Field(default=11, ge=1, le=66)
    carrier_freq_ghz: float = Field(default=20.0, gt=0.1)
    tx_power_dbw: float = Field(default=15.0)
    rx_antenna_gain_dbi: float = Field(default=32.0)


class SimulationRequestContract(BaseModel):
    """Uygulama ile simülasyon motoru (MATLAB veya Mock) arasındaki sürümLü girdi sözleşmesi."""

    schema_version: str = Field(default=CURRENT_SCHEMA_VERSION, frozen=True)
    scenario_id: str
    scenario_name: str
    seed: int = Field(default=42, description="Deterministik tekrarlanabilirlik tohumu")
    duration_sec: int = Field(default=600, ge=10, le=86400)
    time_step_sec: int = Field(default=10, ge=1, le=300)
    constellation: ConstellationConfig
    channel_model: ChannelModelType = ChannelModelType.ITU_R_P618
    rain_rate_mm_hr: float = Field(default=5.0, ge=0.0)
    handover_hysteresis_db: float = Field(default=3.0, ge=0.0, le=15.0)
    ground_users: List[GroundUserConfig]

    def compute_deterministic_hash(self) -> str:
        """Aynı parametreler, seed ve şema sürümü için deterministik özet üretir."""
        payload = self.model_dump(mode="json")
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


class TimeStepMetric(BaseModel):
    time_sec: int
    user_id: str
    serving_satellite_id: str
    elevation_deg: float
    slant_range_km: float
    propagation_delay_ms: float
    doppler_shift_khz: float
    path_loss_db: float
    received_power_dbw: float
    snr_db: float
    is_covered: bool
    handover_occurred: bool = False
    previous_satellite_id: Optional[str] = None


class HandoverEventRecord(BaseModel):
    time_sec: int
    user_id: str
    from_satellite_id: str
    to_satellite_id: str
    reason: str = "SNR_HYSTERESIS"
    snr_delta_db: Optional[float] = None


class SimulationSummary(BaseModel):
    coverage_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    avg_snr_db: Optional[float] = None
    min_snr_db: Optional[float] = None
    max_snr_db: Optional[float] = None
    average_delay_ms: Optional[float] = None
    max_abs_doppler_khz: Optional[float] = None
    total_handovers: int = Field(default=0, ge=0)


class SimulationResultContract(BaseModel):
    """Simülasyon motorundan dönen standart çıktı sözleşmesi (v1.0.0)."""

    schema_version: str = Field(default=CURRENT_SCHEMA_VERSION)
    engine_name: str
    engine_version: str = Field(default="v1.0.0")
    scenario_id: str
    scenario_hash: str
    seed: int
    executed_at_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    summary: SimulationSummary
    time_series: List[TimeStepMetric] = Field(default_factory=list)
    handover_events: List[HandoverEventRecord] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)