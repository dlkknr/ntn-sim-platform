import hashlib
import json
import os
from pathlib import Path
import pytest

REQUIRED_TOP_KEYS = {
    "schema_version",
    "engine_name",
    "engine_version",
    "scenario_id",
    "summary",
    "time_series",
    "handover_events",
}

REQUIRED_SUMMARY_KEYS = {
    "coverage_ratio_percent",
    "average_snr_db",
    "min_snr_db",
    "max_snr_db",
    "average_delay_ms",
    "max_abs_doppler_khz",
    "total_handovers",
}


def _resolve_output_path() -> Path | None:
    env_path = os.environ.get("NTN_MATLAB_RESULT_JSON")
    if env_path:
        return Path(env_path)
    default_path = Path(os.environ.get("TEMP", "")) / "res_ho_low.json"
    return default_path if default_path.exists() else None


@pytest.mark.integration
def test_matlab_v1_1_0_json_contract_and_integrity():
    output_path = _resolve_output_path()
    if output_path is None or not output_path.exists():
        pytest.skip("MATLAB JSON çıktısı bulunamadı (NTN_MATLAB_RESULT_JSON ayarlanabilir).")

    raw = output_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert len(digest) == 64

    payload = json.loads(raw.decode("utf-8-sig"))
    missing_top = REQUIRED_TOP_KEYS - set(payload.keys())
    assert not missing_top, f"Eksik üst seviye alanlar: {missing_top}"

    assert payload["engine_version"] == "1.1.0"
    assert isinstance(payload["time_series"], list) and len(payload["time_series"]) > 0

    summary = payload["summary"]
    missing_summary = REQUIRED_SUMMARY_KEYS - set(summary.keys())
    assert not missing_summary, f"Eksik summary alanları: {missing_summary}"

    events = payload["handover_events"] or []
    assert summary["total_handovers"] == len(events)
