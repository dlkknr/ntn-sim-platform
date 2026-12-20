from __future__ import annotations
import math
from typing import Callable, Optional
import numpy as np
from app.domain.contracts import (
    CURRENT_SCHEMA_VERSION,
    HandoverEventRecord,
    SimulationRequestContract,
    SimulationResultContract,
    SimulationSummary,
    TimeStepMetric,
)
from app.patterns.strategies import CHANNEL_STRATEGY_MAP
from app.ports.simulation_port import SimulationEnginePort

EARTH_RADIUS_KM = 6371.0
SPEED_OF_LIGHT_KM_S = 299792.458
BOLTZMANN_DBW_PER_K_HZ = -228.6
SYSTEM_NOISE_TEMP_K = 290.0
CHANNEL_BW_HZ = 20e6  # 20 MHz örnek kanal genişliği


class MockNTNEngineAdapter(SimulationEnginePort):
    """
    MATLAB olmadan çalışan deterministik NTN simülasyon motoru (Adapter).
    Aynı request + seed ile birebir aynı çıktıyı üretir.
    """

    @property
    def engine_name(self) -> str:
        return "MockNTNEngineAdapter"

    @property
    def engine_version(self) -> str:
        return CURRENT_SCHEMA_VERSION

    def run_simulation(
        self,
        request: SimulationRequestContract,
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> SimulationResultContract:
        rng = np.random.default_rng(request.seed)
        strategy = CHANNEL_STRATEGY_MAP[request.channel_model]

        const = request.constellation
        total_sats = const.num_planes * const.sats_per_plane
        sat_ids = [f"{const.orbit_type.value}-SAT-{i+1:03d}" for i in range(total_sats)]

        # Yörünge açısal hızı (basitleştirilmiş Kepler yaklaşımı)
        mu = 398600.4418  # km^3/s^2
        orbit_radius_km = EARTH_RADIUS_KM + const.altitude_km
        omega_rad_s = math.sqrt(mu / (orbit_radius_km ** 3))

        # Her uyduya başlangıç faz açısı ver (seed ile deterministik)
        base_phases = np.linspace(0, 2 * math.pi, total_sats, endpoint=False) + float(
            rng.uniform(-0.15, 0.15)
        )

        # Gürültü tabanı (dBW)
        noise_power_dbw = (
            BOLTZMANN_DBW_PER_K_HZ
            + 10.0 * math.log10(SYSTEM_NOISE_TEMP_K)
            + 10.0 * math.log10(CHANNEL_BW_HZ)
        )

        time_series: list[TimeStepMetric] = []
        handover_events: list[HandoverEventRecord] = []

        # Kullanıcı bazında aktif uydu ve son SNR takibi
        active_sat: dict[str, Optional[str]] = {u.user_id: None for u in request.ground_users}
        last_snr: dict[str, float] = {u.user_id: -999.0 for u in request.ground_users}

        steps = list(range(0, request.duration_sec + 1, request.time_step_sec))
        num_steps = max(len(steps), 1)

        for idx, t_sec in enumerate(steps):
            for u_idx, user in enumerate(request.ground_users):
                best_sat_id = sat_ids[0]
                best_elev = -90.0
                best_range = orbit_radius_km
                best_rel_vel_km_s = 0.0

                for s_idx, sat_id in enumerate(sat_ids):
                    phase = (
                        base_phases[s_idx]
                        + omega_rad_s * t_sec
                        + (u_idx * 0.35)
                        + math.radians(user.latitude_deg) * 0.02
                    )
                    # Basitleştirilmiş yörünge geçiş açısı (-pi/2 .. pi/2)
                    central_angle = abs(math.sin(phase)) * 0.45
                    cos_psi = math.cos(central_angle)
                    sin_psi = math.sin(central_angle)

                    slant_range = math.sqrt(
                        max(1.0, EARTH_RADIUS_KM**2 + orbit_radius_km**2 - 2 * EARTH_RADIUS_KM * orbit_radius_km * cos_psi)
                    )
                    # Yükseklik açısı (elevation angle)
                    cos_elev = max(-1.0, min(1.0, (orbit_radius_km * sin_psi) / slant_range))
                    elev_deg = math.degrees(math.acos(cos_elev)) - (90.0 - abs(math.cos(phase)) * 85.0)
                    elev_deg = max(-15.0, min(90.0, elev_deg))

                    # Radyal bağıl hız yaklaşımı (Doppler için)
                    rel_vel = orbit_radius_km * omega_rad_s * math.cos(phase) * 0.35

                    if elev_deg > best_elev:
                        best_elev = elev_deg
                        best_sat_id = sat_id
                        best_range = slant_range
                        best_rel_vel_km_s = rel_vel

                is_covered = best_elev >= user.min_elevation_deg
                delay_ms = (best_range / SPEED_OF_LIGHT_KM_S) * 1000.0
                freq_hz = const.carrier_freq_ghz * 1e9
                doppler_khz = (best_rel_vel_km_s * 1000.0 / 299792458.0) * freq_hz / 1000.0

                # Serbest uzay yol kaybı (FSPL)
                wavelength_m = 299792458.0 / freq_hz
                distance_m = max(1000.0, best_range * 1000.0)
                fspl_db = 20.0 * math.log10(4.0 * math.pi * distance_m / wavelength_m)

                extra_loss_db = strategy.compute_extra_loss_db(request, best_elev, rng)
                total_path_loss_db = fspl_db + extra_loss_db
                rx_power_dbw = (
                    const.tx_power_dbw
                    + const.rx_antenna_gain_dbi
                    - total_path_loss_db
                )
                snr_db = rx_power_dbw - noise_power_dbw

                handover_occurred = False
                prev_sat = active_sat[user.user_id]

                if is_covered:
                    if prev_sat is None:
                        active_sat[user.user_id] = best_sat_id
                    elif prev_sat != best_sat_id:
                        snr_gain = snr_db - last_snr[user.user_id]
                        if snr_gain >= request.handover_hysteresis_db:
                            handover_occurred = True
                            handover_events.append(
                                HandoverEventRecord(
                                    time_sec=t_sec,
                                    user_id=user.user_id,
                                    from_satellite_id=prev_sat,
                                    to_satellite_id=best_sat_id,
                                    reason=f"SNR gain {snr_gain:.2f} dB >= hysteresis {request.handover_hysteresis_db:.2f} dB",
                                    snr_before_db=round(last_snr[user.user_id], 2),
                                    snr_after_db=round(snr_db, 2),
                                )
                            )
                            active_sat[user.user_id] = best_sat_id
                    last_snr[user.user_id] = snr_db
                else:
                    active_sat[user.user_id] = None

                time_series.append(
                    TimeStepMetric(
                        time_sec=t_sec,
                        user_id=user.user_id,
                        serving_satellite_id=best_sat_id,
                        elevation_deg=round(best_elev, 2),
                        slant_range_km=round(best_range, 2),
                        propagation_delay_ms=round(delay_ms, 2),
                        doppler_shift_khz=round(doppler_khz, 2),
                        path_loss_db=round(total_path_loss_db, 2),
                        received_power_dbw=round(rx_power_dbw, 2),
                        snr_db=round(snr_db, 2),
                        is_covered=is_covered,
                        handover_occurred=handover_occurred,
                        previous_satellite_id=prev_sat if handover_occurred else None,
                    )
                )

            if progress_callback is not None:
                pct = int(((idx + 1) / num_steps) * 100)
                progress_callback(pct, f"Adım {t_sec}/{request.duration_sec} sn işlendi")

        covered_count = sum(1 for m in time_series if m.is_covered)
        coverage_ratio = (covered_count / max(len(time_series), 1)) * 100.0
        snrs = [m.snr_db for m in time_series]
        delays = [m.propagation_delay_ms for m in time_series]
        dopplers = [abs(m.doppler_shift_khz) for m in time_series]

        summary = SimulationSummary(
            coverage_ratio_percent=round(coverage_ratio, 2),
            average_snr_db=round(float(np.mean(snrs)), 2),
            min_snr_db=round(float(np.min(snrs)), 2),
            max_snr_db=round(float(np.max(snrs)), 2),
            average_delay_ms=round(float(np.mean(delays)), 2),
            max_abs_doppler_khz=round(float(np.max(dopplers)), 2),
            total_handovers=len(handover_events),
        )

        return SimulationResultContract(
            engine_name=self.engine_name,
            engine_version=self.engine_version,
            scenario_id=request.scenario_id,
            scenario_hash=request.compute_deterministic_hash(),
            seed=request.seed,
            summary=summary,
            time_series=time_series,
            handover_events=handover_events,
            metadata={
                "orbit_type": const.orbit_type.value,
                "channel_model": request.channel_model.value,
                "total_satellites": total_sats,
            },
        )