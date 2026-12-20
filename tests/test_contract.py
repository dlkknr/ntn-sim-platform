from app.domain.contracts import (
    ChannelModelType,
    ConstellationConfig,
    GroundUserConfig,
    OrbitType,
    SimulationRequestContract,
)


def test_same_input_produces_same_hash():
    req1 = SimulationRequestContract(
        scenario_id="SCN-01",
        scenario_name="LEO Istanbul Test",
        seed=42,
        duration_sec=120,
        time_step_sec=10,
        constellation=ConstellationConfig(orbit_type=OrbitType.LEO),
        channel_model=ChannelModelType.ITU_R_P618,
        ground_users=[
            GroundUserConfig(user_id="U1", latitude_deg=41.0, longitude_deg=29.0)
        ],
    )
    req2 = SimulationRequestContract(
        scenario_id="SCN-01",
        scenario_name="LEO Istanbul Test",
        seed=42,
        duration_sec=120,
        time_step_sec=10,
        constellation=ConstellationConfig(orbit_type=OrbitType.LEO),
        channel_model=ChannelModelType.ITU_R_P618,
        ground_users=[
            GroundUserConfig(user_id="U1", latitude_deg=41.0, longitude_deg=29.0)
        ],
    )

    assert req1.compute_deterministic_hash() == req2.compute_deterministic_hash()