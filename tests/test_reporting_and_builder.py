from app.adapters.mock_engine_adapter import MockNTNEngineAdapter
from app.domain.contracts import ChannelModelType
from app.patterns.report_template import HtmlReportGenerator, MarkdownReportGenerator
from app.patterns.scenario_builder import ScenarioBuilder


def test_reports_and_reproducibility_across_runs():
    builder = (
        ScenarioBuilder()
        .with_identity("SCN-RPT-01", "Report & Reproducibility Test")
        .with_timing_and_seed(duration_sec=120, time_step_sec=20, seed=77)
        .with_leo_constellation(altitude_km=600.0, num_planes=4, sats_per_plane=6)
        .with_channel(ChannelModelType.ITU_R_P618, rain_rate_mm_hr=5.0)
        .with_handover_hysteresis(2.0)
        .add_ground_user("U-1", 37.5858, 36.9371)
    )
    req = builder.build()
    engine = MockNTNEngineAdapter()

    r1 = engine.run_simulation(req)
    r2 = engine.run_simulation(req)

    assert r1.scenario_hash == r2.scenario_hash
    assert r1.summary == r2.summary

    md_text = MarkdownReportGenerator().generate(r1)
    html_text = HtmlReportGenerator().generate(r1)

    assert "SCN-RPT-01" in md_text
    assert r1.scenario_hash in md_text
    assert "<!DOCTYPE html>" in html_text
    assert r1.scenario_hash in html_text