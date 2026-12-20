from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from app.domain.contracts import SimulationResultContract
from app.ports.repository_port import SimulationRepositoryPort


class JsonSimulationRepository(SimulationRepositoryPort):
    """
    Repository Deseni: Her çalıştırmayı sürüm, seed ve scenario_hash
    bilgisiyle birlikte JSON dosyası olarak saklar.
    """

    def __init__(self, storage_dir: str = "data/runs") -> None:
        project_root = Path(__file__).resolve().parents[2]
        target = Path(storage_dir)
        self._dir = (target if target.is_absolute() else (project_root / target)).resolve()
        self._dir.mkdir(parents=True, exist_ok=True)

    def save_result(self, result: SimulationResultContract) -> str:
        timestamp_slug = result.executed_at_utc.replace(":", "-").replace("+", "Z")
        run_id = f"{result.scenario_id}_seed{result.seed}_{result.scenario_hash}_{timestamp_slug}"
        file_path = (self._dir / f"{run_id}.json").resolve()
        file_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        return run_id

    def get_by_run_id(self, run_id: str) -> Optional[SimulationResultContract]:
        safe_name = Path(run_id).name
        if safe_name != run_id:
            return None
        file_path = (self._dir / f"{safe_name}.json").resolve()
        if file_path.parent != self._dir or not file_path.exists():
            return None
        raw = file_path.read_text(encoding="utf-8")
        return SimulationResultContract.model_validate_json(raw)

    def list_runs(self) -> List[dict]:
        items: List[tuple[float, str, dict]] = []
        for path in self._dir.glob("*.json"):
            try:
                stat = path.stat()
                data = json.loads(path.read_text(encoding="utf-8"))
                mtime = float(stat.st_mtime)
                exec_ts = str(data.get("executed_at_utc") or "")
                items.append(
                    (
                        mtime,
                        exec_ts,
                        {
                            "run_id": path.stem,
                            "scenario_id": data.get("scenario_id"),
                            "schema_version": data.get("schema_version"),
                            "engine_name": data.get("engine_name"),
                            "seed": data.get("seed"),
                            "scenario_hash": data.get("scenario_hash"),
                            "executed_at_utc": data.get("executed_at_utc"),
                            "summary": data.get("summary"),
                        },
                    )
                )
            except Exception:
                continue

        items.sort(key=lambda row: (row[0], row[1]), reverse=True)
        return [row[2] for row in items]