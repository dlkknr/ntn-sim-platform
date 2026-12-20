function run_ntn_simulation(request_json_path, result_json_path)
% Sürümlü JSON sözleşmesini (v1.0.0) okur, LEO/MEO bağlantı bütçesi,
% gecikme, Doppler ve handover metriklerini hesaplar ve result.json yazar.

    raw_text = fileread(request_json_path);
    req = jsondecode(raw_text);

    if isfield(req, 'seed')
        rng(req.seed, 'twister');
    else
        rng(42, 'twister');
    end

    earth_radius_km = 6371.0;
    c_km_s = 299792.458;

    alt_km = req.constellation.altitude_km;
    r_orb = earth_radius_km + alt_km;
    mu = 398600.4418;
    omega = sqrt(mu / (r_orb ^ 3));

    num_planes = req.constellation.num_planes;
    sats_per_plane = req.constellation.sats_per_plane;
    total_sats = max(1, num_planes * sats_per_plane);

    freq_hz = req.constellation.carrier_freq_ghz * 1e9;
    tx_dbw = req.constellation.tx_power_dbw;
    rx_gain_dbi = req.constellation.rx_antenna_gain_dbi;
    noise_dbw = -228.6 + 10*log10(290.0) + 10*log10(20e6);

    hysteresis_db = 3.0;
    if isfield(req, 'handover_hysteresis_db')
        hysteresis_db = req.handover_hysteresis_db;
    end

    rain_rate = 5.0;
    if isfield(req, 'rain_rate_mm_hr')
        rain_rate = req.rain_rate_mm_hr;
    end

    steps = 0:req.time_step_sec:req.duration_sec;
    users = req.ground_users;
    if isstruct(users)
        num_users = numel(users);
    else
        num_users = 1;
    end

    ts_cell = {};
    ho_cell = {};

    active_sat = strings(1, num_users);
    last_snr = ones(1, num_users) * (-999.0);

    for i = 1:numel(steps)
        t_sec = steps(i);
        for u = 1:num_users
            if isstruct(users)
                usr = users(u);
            else
                usr = users;
            end

            best_elev = -90.0;
            best_range = r_orb;
            best_vel = 0.0;
            best_sat = sprintf('%s-SAT-001', req.constellation.orbit_type);

            for s = 1:total_sats
                phase = (2*pi*(s-1)/total_sats) + omega * t_sec + (u-1)*0.35;
                psi = abs(sin(phase)) * 0.45;
                slant_r = sqrt(max(1.0, earth_radius_km^2 + r_orb^2 - 2*earth_radius_km*r_orb*cos(psi)));
                elev = max(-15.0, min(90.0, 90.0 - abs(cos(phase))*85.0));
                vel = r_orb * omega * cos(phase) * 0.35;

                if elev > best_elev
                    best_elev = elev;
                    best_range = slant_r;
                    best_vel = vel;
                    best_sat = sprintf('%s-SAT-%03d', req.constellation.orbit_type, s);
                end
            end

            min_el = 10.0;
            if isfield(usr, 'min_elevation_deg')
                min_el = usr.min_elevation_deg;
            end
            is_cov = best_elev >= min_el;

            delay_ms = (best_range / c_km_s) * 1000.0;
            doppler_khz = (best_vel * 1000.0 / 299792458.0) * freq_hz / 1000.0;
            lambda_m = 299792458.0 / freq_hz;
            fspl_db = 20.0 * log10(4.0 * pi * max(1000.0, best_range*1000.0) / lambda_m);

            extra_loss = max(0.0, (rain_rate^0.72) * 0.25 + randn()*0.5);
            total_loss = fspl_db + extra_loss;
            rx_dbw = tx_dbw + rx_gain_dbi - total_loss;
            snr_db = rx_dbw - noise_dbw;

            ho_occurred = false;
            prev_sat_val = '';
            uid_str = string(usr.user_id);

            if is_cov
                if strlength(active_sat(u)) == 0
                    active_sat(u) = string(best_sat);
                elseif active_sat(u) ~= string(best_sat)
                    if (snr_db - last_snr(u)) >= hysteresis_db
                        ho_occurred = true;
                        prev_sat_val = char(active_sat(u));
                        ho_item = struct( ...
                            'time_sec', t_sec, ...
                            'user_id', char(uid_str), ...
                            'from_satellite_id', prev_sat_val, ...
                            'to_satellite_id', best_sat, ...
                            'reason', 'SNR hysteresis threshold exceeded', ...
                            'snr_before_db', round(last_snr(u), 2), ...
                            'snr_after_db', round(snr_db, 2) ...
                        );
                        ho_cell{end+1} = ho_item; %#ok<AGROW>
                        active_sat(u) = string(best_sat);
                    end
                end
                last_snr(u) = snr_db;
            else
                active_sat(u) = "";
            end

            item = struct( ...
                'time_sec', t_sec, ...
                'user_id', char(uid_str), ...
                'serving_satellite_id', best_sat, ...
                'elevation_deg', round(best_elev, 2), ...
                'slant_range_km', round(best_range, 2), ...
                'propagation_delay_ms', round(delay_ms, 2), ...
                'doppler_shift_khz', round(doppler_khz, 2), ...
                'path_loss_db', round(total_loss, 2), ...
                'received_power_dbw', round(rx_dbw, 2), ...
                'snr_db', round(snr_db, 2), ...
                'is_covered', is_cov, ...
                'handover_occurred', ho_occurred, ...
                'previous_satellite_id', prev_sat_val ...
            );
            ts_cell{end+1} = item; %#ok<AGROW>
        end
    end

    n_items = numel(ts_cell);
    cov_count = 0;
    snr_arr = zeros(1, max(1, n_items));
    delay_arr = zeros(1, max(1, n_items));
    dop_arr = zeros(1, max(1, n_items));

    for k = 1:n_items
        if ts_cell{k}.is_covered
            cov_count = cov_count + 1;
        end
        snr_arr(k) = ts_cell{k}.snr_db;
        delay_arr(k) = ts_cell{k}.propagation_delay_ms;
        dop_arr(k) = abs(ts_cell{k}.doppler_shift_khz);
    end

    summary_struct = struct( ...
        'coverage_ratio_percent', round((cov_count / max(1, n_items)) * 100.0, 2), ...
        'average_snr_db', round(mean(snr_arr), 2), ...
        'min_snr_db', round(min(snr_arr), 2), ...
        'max_snr_db', round(max(snr_arr), 2), ...
        'average_delay_ms', round(mean(delay_arr), 2), ...
        'max_abs_doppler_khz', round(max(dop_arr), 2), ...
        'total_handovers', numel(ho_cell) ...
    );

    if isempty(ho_cell)
        ho_out = [];
    else
        ho_out = ho_cell;
    end

    out_struct = struct( ...
        'schema_version', req.schema_version, ...
        'engine_name', 'MATLAB-Engine', ...
        'engine_version', '1.0.0', ...
        'scenario_id', req.scenario_id, ...
        'scenario_hash', '', ...
        'seed', req.seed, ...
        'executed_at_utc', char(datetime('now', 'TimeZone', 'UTC', 'Format', 'yyyy-MM-dd''T''HH:mm:ss''Z''')), ...
        'summary', summary_struct, ...
        'time_series', {ts_cell}, ...
        'handover_events', {ho_out}, ...
        'metadata', struct('source', 'run_ntn_simulation.m') ...
    );

    fid = fopen(char(result_json_path), 'w');
    fwrite(fid, jsonencode(out_struct, 'PrettyPrint', true), 'char');
    fclose(fid);
end