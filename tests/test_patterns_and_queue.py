import time
from pathlib import Path
from app.adapters.json_sqlite_repository import JsonSimulationRepository
from app.adapters.mock_engine_adapter import MockNTNEngineAdapter
from app.application.job_queue import AsyncSimulationJobQueue
from app.domain.contracts import ChannelModelType
from app.patterns.commands import RunSimulationCommand
from app.patterns.event_bus import SimulationEventBus
from app.patterns.scenario_builder import ScenarioBuilder


def test_builder_command_observer_repository_and_queue(tmp_path: Path):
    bus = SimulationEventBus()
    observed_events: list[str] = []
    bus.subscribe("*", lambda ev: observed_events.append(ev["event_type"]))

    repo = JsonSimulationRepository(storage_dir=str(tmp_path / "runs"))
    engine = MockNTNEngineAdapter()
    queue_mgr = AsyncSimulationJobQueue(event_bus=bus)

    # Observer ile kuyruk ilerlemesini senkronize et
    def sync_progress(ev: dict) -> None:
        p = ev["payload"]
        queue_mgr.update_progress(p["job_id"], p["progress_pct"], p["message"])

    bus.subscribe("progress", sync_progress)

    request = (
        ScenarioBuilder()
        .with_identity("SCN-BLD-01", "Builder & Queue Test")
        .with_timing_and_seed(duration_sec=120, time_step_sec=20, seed=99)
        .with_leo_constellation(altitude_km=550.0, num_planes=3, sats_per_plane=5)
        .with_channel(ChannelModelType.ITU_R_P618, rain_rate_mm_hr=12.0)
        .with_handover_hysteresis(2.0)
        .add_ground_user("U-KSM", 37.5858, 36.9371)
        .build()
    )

    cmd = RunSimulationCommand(
        job_id="JOB-TEST-01",
        request=request,
        engine=engine,
        repository=repo,
        event_bus=bus,
    )
    queue_mgr.enqueue(cmd, job_id="JOB-TEST-01")

    deadline = time.time() + 5.0
    job_info = None
    while time.time() < deadline:
        job_info = queue_mgr.get_job("JOB-TEST-01")
        if job_info and job_info["status"] in ("COMPLETED", "FAILED"):
            break
        time.sleep(0.05)

    queue_mgr.shutdown()

    assert job_info is not None
    assert job_info["status"] == "COMPLETED"
    assert job_info["run_id"] is not None

    saved = repo.get_by_run_id(job_info["run_id"])
    assert saved is not None
    assert saved.scenario_hash == request.compute_deterministic_hash()
    assert "job_started" in observed_events
    assert "progress" in observed_events
    assert "job_completed" in observed_events