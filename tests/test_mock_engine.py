from app.adapters.mock_engine_adapter import MockNTNEngineAdapter
from app.domain.contracts import (
    ChannelModelType,
    ConstellationConfig,
    GroundUserConfig,
    OrbitType,
    SimulationRequestContract,
)


def _sample_request(seed: int = 42, orbit: OrbitType = OrbitType.LEO) -> SimulationRequestContract:
    alt = 600.0 if orbit == OrbitType.LEO else 10000.0
    return SimulationRequestContract(
        scenario_id="SCN-MOCK-01",
        scenario_name="NTN Mock Reproducibility Check",
        seed=seed,
        duration_sec=180,
        time_step_sec=10,
        constellation=ConstellationConfig(
            orbit_type=orbit,
            altitude_km=alt,
            num_planes=4,
            sats_per_plane=6,
        ),
        channel_model=ChannelModelType.ITU_R_P618,
        rain_rate_mm_hr=8.0,
        ground_users=[
            GroundUserConfig(user_id="USER-IST", latitude_deg=41.0082, longitude_deg=28.9784)
        ],
    )


def test_mock_engine_is_deterministic_with_same_seed():
    engine = MockNTNEngineAdapter()
    req = _sample_request(seed=123)

    res1 = engine.run_simulation(req)
    res2 = engine.run_simulation(req)

    assert res1.summary == res2.summary
    assert res1.time_series == res2.time_series
    assert res1.handover_events == res2.handover_events


def test_leo_has_lower_delay_than_meo():
    engine = MockNTNEngineAdapter()
    leo_res = engine.run_simulation(_sample_request(seed=42, orbit=OrbitType.LEO))
    meo_res = engine.run_simulation(_sample_request(seed=42, orbit=OrbitType.MEO))

    assert leo_res.summary.average_delay_ms < meo_res.summary.average_delay_ms