from __future__ import annotations

import glob
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Optional

from app.domain.contracts import (
    CURRENT_SCHEMA_VERSION,
    SimulationRequestContract,
    SimulationResultContract,
)
from app.ports.simulation_port import SimulationEnginePort


class MatlabEngineAdapter(SimulationEnginePort):
    """
    Adapter Deseni: JSON veri sözleşmesini (v1.0.0) MATLAB'a aktarır,
    `run_ntn_simulation.m` betiğini çalıştırır, `.mat` izlenebilirlik dosyasını
    korur ve dönen JSON çıktısını `SimulationResultContract` nesnesine dönüştürür.
    """

    def __init__(
        self,
        script_dir: str = "matlab_engine",
        matlab_executable: str = "matlab",
        artifacts_dir: str = "data/matlab_artifacts",
        timeout_sec: int = 120,
    ) -> None:
        self._script_dir = Path(script_dir).resolve()
        self._matlab_executable = matlab_executable
        self._artifacts_dir = Path(artifacts_dir).resolve()
        self._timeout_sec = timeout_sec

    @property
    def engine_name(self) -> str:
        return "MatlabEngineAdapter"

    @property
    def engine_version(self) -> str:
        return CURRENT_SCHEMA_VERSION

    def _resolve_matlab_executable(self) -> Optional[str]:
        found = shutil.which(self._matlab_executable)
        if found:
            return found

        candidate_patterns = [
            r"C:\Program Files\MATLAB\*\bin\matlab.exe",
            r"C:\Program Files (x86)\MATLAB\*\bin\matlab.exe",
        ]
        for pattern in candidate_patterns:
            matches = sorted(glob.glob(pattern), reverse=True)
            if matches:
                return matches[0]
        return None

    def is_matlab_available(self) -> bool:
        return self._resolve_matlab_executable() is not None

    @staticmethod
    def _compute_scenario_hash(request: SimulationRequestContract) -> str:
        payload = json.dumps(
            request.model_dump(mode="json"),
            sort_keys=True,
            ensure_ascii=False,
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    @staticmethod
    def _to_finite_float(value: Any) -> Optional[float]:
        if value is None or isinstance(value, bool):
            return None
        try:
            num = float(value)
        except (TypeError, ValueError):
            return None
        return num if math.isfinite(num) else None

    @classmethod
    def _normalize_summary(cls, raw_result: dict[str, Any]) -> None:
        summary = raw_result.get("summary")
        if not isinstance(summary, dict):
            summary = {}
            raw_result["summary"] = summary

        time_series = raw_result.get("time_series")
        items = time_series if isinstance(time_series, list) else []

        covered_flags: list[bool] = []
        snr_values: list[float] = []
        delay_values: list[float] = []
        abs_doppler_values: list[float] = []
        handover_count = 0

        for item in items:
            if not isinstance(item, dict):
                continue
            if "is_covered" in item:
                covered_flags.append(bool(item.get("is_covered")))
            snr = cls._to_finite_float(item.get("snr_db"))
            if snr is not None:
                snr_values.append(snr)
            delay = cls._to_finite_float(item.get("propagation_delay_ms"))
            if delay is not None:
                delay_values.append(delay)
            doppler = cls._to_finite_float(item.get("doppler_shift_khz"))
            if doppler is not None:
                abs_doppler_values.append(abs(doppler))
            if bool(item.get("handover_occurred")):
                handover_count += 1

        # coverage_ratio (0.0 - 1.0)
        existing_ratio = cls._to_finite_float(summary.get("coverage_ratio"))
        pct_ratio = cls._to_finite_float(summary.get("coverage_ratio_percent"))
        if existing_ratio is None or (existing_ratio == 0.0 and covered_flags and any(covered_flags)):
            if pct_ratio is not None:
                summary["coverage_ratio"] = round(pct_ratio / 100.0, 4)
            elif covered_flags:
                summary["coverage_ratio"] = round(sum(covered_flags) / len(covered_flags), 4)
            else:
                summary["coverage_ratio"] = 0.0

        # avg_snr_db
        existing_avg_snr = cls._to_finite_float(summary.get("avg_snr_db"))
        matlab_avg_snr = cls._to_finite_float(summary.get("average_snr_db"))
        if existing_avg_snr is None:
            if matlab_avg_snr is not None:
                summary["avg_snr_db"] = round(matlab_avg_snr, 2)
            elif snr_values:
                summary["avg_snr_db"] = round(sum(snr_values) / len(snr_values), 2)

        # Eksik kalan diğer özet alanları için güvenli yedekler
        if cls._to_finite_float(summary.get("min_snr_db")) is None and snr_values:
            summary["min_snr_db"] = round(min(snr_values), 2)
        if cls._to_finite_float(summary.get("max_snr_db")) is None and snr_values:
            summary["max_snr_db"] = round(max(snr_values), 2)
        if cls._to_finite_float(summary.get("average_delay_ms")) is None and delay_values:
            summary["average_delay_ms"] = round(sum(delay_values) / len(delay_values), 2)
        if cls._to_finite_float(summary.get("max_abs_doppler_khz")) is None and abs_doppler_values:
            summary["max_abs_doppler_khz"] = round(max(abs_doppler_values), 2)
        if summary.get("total_handovers") is None:
            events = raw_result.get("handover_events")
            summary["total_handovers"] = len(events) if isinstance(events, list) else handover_count

    def run_simulation(
        self,
        request: SimulationRequestContract,
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> SimulationResultContract:
        exe_path = self._resolve_matlab_executable()
        if not exe_path:
            raise RuntimeError(
                f"MATLAB çalıştırılabilir dosyası ('{self._matlab_executable}') bulunamadı. "
                "MockNTNEngineAdapter kullanabilir veya MATLAB'ı PATH'e ekleyebilirsiniz."
            )

        if not (self._script_dir / "run_ntn_simulation.m").exists():
            raise FileNotFoundError(
                f"MATLAB betiği bulunamadı: {self._script_dir / 'run_ntn_simulation.m'}"
            )

        if progress_callback:
            progress_callback(10, "JSON sözleşmesi MATLAB için hazırlanıyor")

        self._artifacts_dir.mkdir(parents=True, exist_ok=True)
        scenario_hash = self._compute_scenario_hash(request)

        with tempfile.TemporaryDirectory(prefix="ntn_matlab_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            req_path = tmp_path / "request.json"
            res_path = tmp_path / "result.json"
            mat_tmp_path = tmp_path / "result.mat"

            req_path.write_text(request.model_dump_json(indent=2), encoding="utf-8")

            matlab_cmd = (
                f"addpath('{self._script_dir.as_posix()}');"
                f"run_ntn_simulation('{req_path.as_posix()}','{res_path.as_posix()}');"
                "exit;"
            )

            if progress_callback:
                progress_callback(35, "MATLAB hesap motoru çalışıyor")

            try:
                proc = subprocess.run(
                    [exe_path, "-batch", matlab_cmd],
                    capture_output=True,
                    text=True,
                    timeout=self._timeout_sec,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError(
                    f"MATLAB simülasyonu zaman aşımına uğradı ({self._timeout_sec} sn)."
                ) from exc

            if proc.returncode != 0 or not res_path.exists():
                raise RuntimeError(
                    f"MATLAB simülasyonu başarısız oldu (kod={proc.returncode}): "
                    f"{proc.stderr or proc.stdout}"
                )

            if progress_callback:
                progress_callback(75, ".mat ve .json çıktıları izlenebilirlik için saklanıyor")

            artifact_stem = f"{request.scenario_id}_seed{request.seed}_{scenario_hash[:12]}"
            if mat_tmp_path.exists():
                shutil.copy2(mat_tmp_path, self._artifacts_dir / f"{artifact_stem}.mat")
            shutil.copy2(res_path, self._artifacts_dir / f"{artifact_stem}.json")

            if progress_callback:
                progress_callback(90, "MATLAB çıktısı şema v1.0.0 ile doğrulanıyor")

            raw_result = json.loads(res_path.read_text(encoding="utf-8"))
            if not raw_result.get("scenario_hash"):
                raw_result["scenario_hash"] = scenario_hash

            self._normalize_summary(raw_result)

            return SimulationResultContract.model_validate(raw_result)