from __future__ import annotations

import html
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple, Union
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.domain.contracts import SimulationResultContract

_TR_FALLBACK_TZ = timezone(timedelta(hours=3))


def _get_istanbul_tz() -> Union[ZoneInfo, timezone]:
    try:
        return ZoneInfo("Europe/Istanbul")
    except ZoneInfoNotFoundError:
        return _TR_FALLBACK_TZ


def _pick(obj: Any, *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(obj, dict) and name in obj and obj[name] is not None:
            return obj[name]
        val = getattr(obj, name, None)
        if val is not None:
            return val
    return default


def _to_float(val: Any) -> Optional[float]:
    if isinstance(val, bool) or val is None:
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if num == num and num not in (float("inf"), float("-inf")) else None


def _format_timestamps(raw_utc: Any) -> Tuple[str, str]:
    """UTC damgayı parse edip (UTC metni, TR UTC+3 metni) döndürür."""
    text = str(raw_utc or "").strip()
    if not text:
        return "-", "-"

    normalized = text.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return text, text

    if dt.tzinfo is None:
        dt_utc = dt.replace(tzinfo=timezone.utc)
    else:
        dt_utc = dt.astimezone(timezone.utc)

    dt_local = dt_utc.astimezone(_get_istanbul_tz())
    utc_display = dt_utc.strftime("%Y-%m-%d %H:%M:%S UTC")
    local_display = dt_local.strftime("%Y-%m-%d %H:%M:%S (UTC+3)")
    return utc_display, local_display


class BaseReportGenerator(ABC):
    """Template Method Deseni: Rapor iskeletini sabitler, formatı alt sınıfa bırakır."""

    def generate(self, result: SimulationResultContract) -> str:
        context = self._build_context(result)
        header = self._render_header(context)
        reproducibility = self._render_reproducibility(context)
        metrics = self._render_metrics(context)
        handovers = self._render_handovers(context)
        footer = self._render_footer(context)
        return self._assemble(header, reproducibility, metrics, handovers, footer)

    def _build_context(self, result: SimulationResultContract) -> Dict[str, Any]:
        summary = result.summary

        snr_avg = _to_float(_pick(summary, "avg_snr_db", "mean_snr_db"))
        snr_min = _to_float(_pick(summary, "min_snr_db"))
        snr_max = _to_float(_pick(summary, "max_snr_db"))

        parts = []
        if snr_avg is not None:
            parts.append(f"{snr_avg:.2f} dB")
        bounds = []
        if snr_min is not None:
            bounds.append(f"Min: {snr_min:.2f} dB")
        if snr_max is not None:
            bounds.append(f"Max: {snr_max:.2f} dB")
        if bounds:
            parts.append(f"({', '.join(bounds)})")
        snr_display = " ".join(parts) if parts else "-"

        coverage_khz_or_pct = _to_float(_pick(summary, "coverage_pct"))
        coverage_ratio = _to_float(_pick(summary, "coverage_ratio"))
        if coverage_khz_or_pct is not None:
            coverage_display = f"%{coverage_khz_or_pct:.1f}"
        elif coverage_ratio is not None:
            pct = coverage_ratio * 100.0 if coverage_ratio <= 1.0 else coverage_ratio
            coverage_display = f"%{pct:.1f}"
        else:
            coverage_display = "-"

        delay_avg = _to_float(_pick(summary, "avg_delay_ms", "mean_delay_ms"))
        delay_display = f"{delay_avg:.2f} ms" if delay_avg is not None else "-"

        doppler_khz = _to_float(_pick(summary, "max_abs_doppler_khz", "max_doppler_khz"))
        doppler_hz = _to_float(_pick(summary, "max_abs_doppler_hz", "doppler_max_hz"))
        if doppler_khz is not None:
            doppler_display = f"{doppler_khz:.2f} kHz"
        elif doppler_hz is not None:
            doppler_display = f"{doppler_hz / 1000.0:.2f} kHz"
        else:
            doppler_display = "-"

        handover_raw = _pick(summary, "total_handovers", "handover_count", default=0)
        handover_num = _to_float(handover_raw)
        handover_count = int(handover_num) if handover_num is not None else 0
        handover_events = _pick(result, "handover_events", default=[]) or []

        utc_display, local_display = _format_timestamps(result.executed_at_utc)

        return {
            "scenario_id": str(result.scenario_id),
            "engine_name": str(result.engine_name),
            "engine_version": str(_pick(result, "engine_version", default="v1.0.0")),
            "executed_at_utc": str(result.executed_at_utc),
            "executed_at_utc_display": utc_display,
            "executed_at_local_display": local_display,
            "schema_version": str(result.schema_version),
            "seed": str(result.seed),
            "scenario_hash": str(result.scenario_hash),
            "coverage_display": coverage_display,
            "snr_display": snr_display,
            "delay_display": delay_display,
            "doppler_display": doppler_display,
            "handover_count": handover_count,
            "handover_events": handover_events,
        }

    @abstractmethod
    def _render_header(self, ctx: Dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def _render_reproducibility(self, ctx: Dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def _render_metrics(self, ctx: Dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def _render_handovers(self, ctx: Dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def _render_footer(self, ctx: Dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def _assemble(
        self,
        header: str,
        reproducibility: str,
        metrics: str,
        handovers: str,
        footer: str,
    ) -> str:
        raise NotImplementedError


class MarkdownReportGenerator(BaseReportGenerator):
    def _render_header(self, ctx: Dict[str, Any]) -> str:
        return (
            f"# NTN Simülasyon Raporu — {ctx['scenario_id']}\n"
            f"- **Motor:** {ctx['engine_name']} (`{ctx['engine_version']}`)\n"
            f"- **Çalışma Zamanı:** {ctx['executed_at_local_display']} | {ctx['executed_at_utc_display']}"
        )

    def _render_reproducibility(self, ctx: Dict[str, Any]) -> str:
        return (
            "## 1. Tekrarlanabilirlik ve Veri Sözleşmesi Kaydı\n"
            f"- **Şema Sürümü:** `{ctx['schema_version']}`\n"
            f"- **Tohum (Seed):** `{ctx['seed']}`\n"
            f"- **Senaryo Parmak İzi (Hash):** `{ctx['scenario_hash']}`"
        )

    def _render_metrics(self, ctx: Dict[str, Any]) -> str:
        return (
            "## 2. Performans ve Bağlantı Özeti\n"
            f"- **Kapsama Oranı:** `{ctx['coverage_display']}`\n"
            f"- **Ortalama SNR:** `{ctx['snr_display']}`\n"
            f"- **Ortalama Gecikme:** `{ctx['delay_display']}`\n"
            f"- **Maks. Mutlak Doppler:** `{ctx['doppler_display']}`\n"
            f"- **Toplam El Değiştirme (Handover):** `{ctx['handover_count']}`"
        )

    def _render_handovers(self, ctx: Dict[str, Any]) -> str:
        events = ctx["handover_events"]
        if not events:
            body = "- Simülasyon süresince handover gerçekleşmedi."
        else:
            body = "\n".join(f"- {ev}" for ev in events)
        return f"## 3. El Değiştirme (Handover) Olayları\n{body}"

    def _render_footer(self, ctx: Dict[str, Any]) -> str:
        return "---\n*NTN Simülasyon Platformu — Template Method Rapor Çıktısı*"

    def _assemble(
        self,
        header: str,
        reproducibility: str,
        metrics: str,
        handovers: str,
        footer: str,
    ) -> str:
        return "\n\n".join([header, reproducibility, metrics, handovers, footer])


class HtmlReportGenerator(BaseReportGenerator):
    def _render_header(self, ctx: Dict[str, Any]) -> str:
        scenario = html.escape(ctx["scenario_id"])
        engine = html.escape(ctx["engine_name"])
        version = html.escape(ctx["engine_version"])
        local_time = html.escape(ctx["executed_at_local_display"])
        utc_time = html.escape(ctx["executed_at_utc_display"])
        return (
            f"<h1>NTN Simülasyon Raporu — {scenario}</h1>"
            f"<p><strong>Motor:</strong> {engine} ({version}) | "
            f"<strong>Çalışma Zamanı:</strong> {local_time} ({utc_time})</p>"
        )

    def _render_reproducibility(self, ctx: Dict[str, Any]) -> str:
        schema = html.escape(ctx["schema_version"])
        seed = html.escape(ctx["seed"])
        s_hash = html.escape(ctx["scenario_hash"])
        return (
            "<h2>1. Tekrarlanabilirlik ve Veri Sözleşmesi Kaydı</h2>"
            "<ul>"
            f"<li><strong>Şema Sürümü:</strong> <code>{schema}</code></li>"
            f"<li><strong>Tohum (Seed):</strong> <code>{seed}</code></li>"
            f"<li><strong>Senaryo Parmak İzi (Hash):</strong> <code>{s_hash}</code></li>"
            "</ul>"
        )

    def _render_metrics(self, ctx: Dict[str, Any]) -> str:
        rows = [
            ("Kapsama Oranı", ctx["coverage_display"]),
            ("Ortalama SNR", ctx["snr_display"]),
            ("Ortalama Gecikme", ctx["delay_display"]),
            ("Maks. Mutlak Doppler", ctx["doppler_display"]),
            ("Toplam El Değiştirme (Handover)", str(ctx["handover_count"])),
        ]
        tr_html = "".join(
            f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>"
            for k, v in rows
        )
        return (
            "<h2>2. Performans ve Bağlantı Özeti</h2>"
            "<table border='1' cellpadding='6' cellspacing='0'>"
            f"<tbody>{tr_html}</tbody>"
            "</table>"
        )

    def _render_handovers(self, ctx: Dict[str, Any]) -> str:
        events = ctx["handover_events"]
        if not events:
            body = "<p>Simülasyon süresince handover gerçekleşmedi.</p>"
        else:
            items = "".join(f"<li>{html.escape(str(ev))}</li>" for ev in events)
            body = f"<ul>{items}</ul>"
        return f"<h2>3. El Değiştirme (Handover) Olayları</h2>{body}"

    def _render_footer(self, ctx: Dict[str, Any]) -> str:
        return "<hr><p><small>NTN Simülasyon Platformu — HTML Rapor Çıktısı</small></p>"

    def _assemble(
        self,
        header: str,
        reproducibility: str,
        metrics: str,
        handovers: str,
        footer: str,
    ) -> str:
        return (
            "<!DOCTYPE html><html lang='tr'><head><meta charset='utf-8'>"
            "<style>body{font-family:Arial,sans-serif;max-width:860px;margin:32px auto;line-height:1.5;}"
            "table{border-collapse:collapse;width:100%;max-width:680px;}th{text-align:left;background:#f4f6f8;}</style>"
            "</head><body>"
            f"{header}{reproducibility}{metrics}{handovers}{footer}"
            "</body></html>"
        )