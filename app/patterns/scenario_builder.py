from __future__ import annotations
from typing import List
from app.domain.contracts import (
    CURRENT_SCHEMA_VERSION,
    ChannelModelType,
    ConstellationConfig,
    GroundUserConfig,
    OrbitType,
    SimulationRequestContract,
)
from app.patterns.constellation_strategy import CONSTELLATION_STRATEGY_MAP


class ScenarioBuilder:
    """
    Builder Deseni: Karmaşık NTN senaryo konfigürasyonunu
    adım adım ve okunaklı biçimde inşa eder.
    """

    def __init__(self) -> None:
        self._scenario_id: str = "SCN-DEFAULT"
        self._scenario_name: str = "Default NTN Scenario"
        self._seed: int = 42
        self._duration_sec: int = 300
        self._time_step_sec: int = 10
        self._constellation: ConstellationConfig = CONSTELLATION_STRATEGY_MAP[
            OrbitType.LEO
        ].build_config()
        self._channel_model: ChannelModelType = ChannelModelType.ITU_R_P618
        self._rain_rate_mm_hr: float = 5.0
        self._handover_hysteresis_db: float = 3.0
        self._ground_users: List[GroundUserConfig] = []

    def with_identity(self, scenario_id: str, scenario_name: str) -> "ScenarioBuilder":
        self._scenario_id = scenario_id
        self._scenario_name = scenario_name
        return self

    def with_timing_and_seed(
        self, duration_sec: int, time_step_sec: int, seed: int
    ) -> "ScenarioBuilder":
        self._duration_sec = duration_sec
        self._time_step_sec = time_step_sec
        self._seed = seed
        return self

    def with_leo_constellation(
        self,
        altitude_km: float = 600.0,
        inclination_deg: float = 53.0,
        num_planes: int = 6,
        sats_per_plane: int = 11,
        carrier_freq_ghz: float = 20.0,
        tx_power_dbw: float = 15.0,
        rx_antenna_gain_dbi: float = 32.0,
    ) -> "ScenarioBuilder":
        self._constellation = CONSTELLATION_STRATEGY_MAP[OrbitType.LEO].build_config(
            altitude_km=altitude_km,
            inclination_deg=inclination_deg,
            num_planes=num_planes,
            sats_per_plane=sats_per_plane,
            carrier_freq_ghz=carrier_freq_ghz,
            tx_power_dbw=tx_power_dbw,
            rx_antenna_gain_dbi=rx_antenna_gain_dbi,
        )
        return self

    def with_meo_constellation(
        self,
        altitude_km: float = 10000.0,
        inclination_deg: float = 55.0,
        num_planes: int = 4,
        sats_per_plane: int = 8,
        carrier_freq_ghz: float = 20.0,
        tx_power_dbw: float = 20.0,
        rx_antenna_gain_dbi: float = 34.0,
    ) -> "ScenarioBuilder":
        self._constellation = CONSTELLATION_STRATEGY_MAP[OrbitType.MEO].build_config(
            altitude_km=altitude_km,
            inclination_deg=inclination_deg,
            num_planes=num_planes,
            sats_per_plane=sats_per_plane,
            carrier_freq_ghz=carrier_freq_ghz,
            tx_power_dbw=tx_power_dbw,
            rx_antenna_gain_dbi=rx_antenna_gain_dbi,
        )
        return self

    def with_channel(
        self, channel_model: ChannelModelType, rain_rate_mm_hr: float = 5.0
    ) -> "ScenarioBuilder":
        self._channel_model = channel_model
        self._rain_rate_mm_hr = rain_rate_mm_hr
        return self

    def with_handover_hysteresis(self, hysteresis_db: float) -> "ScenarioBuilder":
        self._handover_hysteresis_db = hysteresis_db
        return self

    def add_ground_user(
        self,
        user_id: str,
        latitude_deg: float,
        longitude_deg: float,
        altitude_m: float = 0.0,
        min_elevation_deg: float = 10.0,
    ) -> "ScenarioBuilder":
        self._ground_users.append(
            GroundUserConfig(
                user_id=user_id,
                latitude_deg=latitude_deg,
                longitude_deg=longitude_deg,
                altitude_m=altitude_m,
                min_elevation_deg=min_elevation_deg,
            )
        )
        return self

    def build(self) -> SimulationRequestContract:
        users = (
            self._ground_users
            if self._ground_users
            else [GroundUserConfig(user_id="U-01", latitude_deg=37.5858, longitude_deg=36.9371)]
        )
        return SimulationRequestContract(
            schema_version=CURRENT_SCHEMA_VERSION,
            scenario_id=self._scenario_id,
            scenario_name=self._scenario_name,
            seed=self._seed,
            duration_sec=self._duration_sec,
            time_step_sec=self._time_step_sec,
            constellation=self._constellation,
            channel_model=self._channel_model,
            rain_rate_mm_hr=self._rain_rate_mm_hr,
            handover_hysteresis_db=self._handover_hysteresis_db,
            ground_users=users,
        )