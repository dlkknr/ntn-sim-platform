from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

from app.adapters.json_sqlite_repository import JsonSimulationRepository
from app.adapters.matlab_engine_adapter import MatlabEngineAdapter
from app.adapters.mock_engine_adapter import MockNTNEngineAdapter
from app.application.job_queue import AsyncSimulationJobQueue
from app.domain.contracts import ChannelModelType, OrbitType
from app.patterns.commands import RunSimulationCommand
from app.patterns.event_bus import SimulationEventBus
from app.patterns.report_template import HtmlReportGenerator, MarkdownReportGenerator
from app.patterns.scenario_builder import ScenarioBuilder

app = FastAPI(title="NTN Simulation Platform", version="1.0.0")

event_bus = SimulationEventBus()
repository = JsonSimulationRepository(storage_dir="data/runs")
mock_engine = MockNTNEngineAdapter()
matlab_engine = MatlabEngineAdapter(script_dir="matlab_engine")
job_queue = AsyncSimulationJobQueue(event_bus=event_bus)


def _on_progress_event(event: dict) -> None:
    payload = event["payload"]
    job_queue.update_progress(
        payload["job_id"], payload["progress_pct"], payload["message"]
    )


event_bus.subscribe("progress", _on_progress_event)


class RunScenarioRequest(BaseModel):
    scenario_id: str = "SCN-LEO-01"
    scenario_name: str = "LEO NTN Link & Handover"
    engine_type: Literal["mock", "matlab"] = "mock"
    orbit_type: OrbitType = OrbitType.LEO
    altitude_km: float = Field(default=600.0, gt=150.0, le=35786.0)
    num_planes: int = Field(default=6, ge=1, le=72)
    sats_per_plane: int = Field(default=11, ge=1, le=66)
    carrier_freq_ghz: float = Field(default=20.0, gt=0.1)
    tx_power_dbw: Optional[float] = Field(default=None)
    rx_antenna_gain_dbi: Optional[float] = Field(default=None)
    channel_model: ChannelModelType = ChannelModelType.ITU_R_P618
    rain_rate_mm_hr: float = Field(default=5.0, ge=0.0)
    handover_hysteresis_db: float = Field(default=3.0, ge=0.0, le=15.0)
    duration_sec: int = Field(default=300, ge=10, le=86400)
    time_step_sec: int = Field(default=10, ge=1, le=300)
    seed: int = Field(default=42)
    user_id: str = "USER-KSM"
    latitude_deg: float = Field(default=37.5858, ge=-90.0, le=90.0)
    longitude_deg: float = Field(default=36.9371, ge=-180.0, le=180.0)


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    html_path = Path(__file__).parent / "static" / "index.html"
    return html_path.read_text(encoding="utf-8")


@app.get("/api/engines")
def engines_status() -> dict:
    return {
        "mock": {"available": True, "name": mock_engine.engine_name},
        "matlab": {
            "available": matlab_engine.is_matlab_available(),
            "name": matlab_engine.engine_name,
        },
    }


@app.post("/api/simulations/run")
def start_simulation(req: RunScenarioRequest) -> dict:
    if req.engine_type == "matlab" and not matlab_engine.is_matlab_available():
        raise HTTPException(
            status_code=503,
            detail="MATLAB motoru şu anda kullanılamıyor; 'mock' motoru seçin veya MATLAB kurulumunu kontrol edin.",
        )

    builder = (
        ScenarioBuilder()
        .with_identity(req.scenario_id, req.scenario_name)
        .with_timing_and_seed(req.duration_sec, req.time_step_sec, req.seed)
        .with_channel(req.channel_model, req.rain_rate_mm_hr)
        .with_handover_hysteresis(req.handover_hysteresis_db)
        .add_ground_user(req.user_id, req.latitude_deg, req.longitude_deg)
    )
    if req.orbit_type == OrbitType.LEO:
        builder.with_leo_constellation(
            altitude_km=req.altitude_km,
            num_planes=req.num_planes,
            sats_per_plane=req.sats_per_plane,
            carrier_freq_ghz=req.carrier_freq_ghz,
        )
    else:
        builder.with_meo_constellation(
            altitude_km=req.altitude_km,
            num_planes=req.num_planes,
            sats_per_plane=req.sats_per_plane,
            carrier_freq_ghz=req.carrier_freq_ghz,
        )

    contract = builder.build()
    selected_engine = matlab_engine if req.engine_type == "matlab" else mock_engine

    cmd = RunSimulationCommand(
        job_id="",
        request=contract,
        engine=selected_engine,
        repository=repository,
        event_bus=event_bus,
    )
    job_id = job_queue.enqueue(cmd)
    cmd.job_id = job_id

    return {
        "job_id": job_id,
        "scenario_hash": contract.compute_deterministic_hash(),
        "schema_version": contract.schema_version,
        "seed": contract.seed,
    }


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = job_queue.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="İş bulunamadı")
    return job


@app.get("/api/runs")
def list_runs() -> list[dict]:
    return repository.list_runs()


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> dict:
    res = repository.get_by_run_id(run_id)
    if not res:
        raise HTTPException(status_code=404, detail="Simülasyon kaydı bulunamadı")
    return res.model_dump()


@app.get("/api/runs/{run_id}/report")
def get_report(run_id: str, fmt: Literal["md", "html"] = "md"):
    res = repository.get_by_run_id(run_id)
    if not res:
        raise HTTPException(status_code=404, detail="Simülasyon kaydı bulunamadı")
    if fmt == "html":
        html = HtmlReportGenerator().generate(res)
        return HTMLResponse(content=html)
    md = MarkdownReportGenerator().generate(res)
    return PlainTextResponse(content=md)


@app.get("/api/events")
def recent_events(limit: int = 50) -> list[dict]:
    return event_bus.recent_events(limit=limit)