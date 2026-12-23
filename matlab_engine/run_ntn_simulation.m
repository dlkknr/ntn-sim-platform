function run_ntn_simulation(request_json_path, result_json_path)
% Sürümlü JSON sözleşmesini (v1.0.0) okur, ECI->ECEF yörünge geometrisi,
% bağlantı bütçesi, gecikme, Doppler ve handover metriklerini hesaplar.

    raw_text = fileread(char(request_json_path));
    req = jsondecode(raw_text);

    if isfield(req, 'seed') && ~isempty(req.seed)
        seed_val = req.seed;
        rng(seed_val, 'twister');
    else
        seed_val = 42;
        rng(seed_val, 'twister');
    end

    % Sabitler (WGS84 / fiziksel birimler)
    earth_radius_km = 6378.137;
    mu_km3_s2       = 398600.4418;
    c_km_s          = 299792.458;
    omega_earth     = 7.2921150e-5;     % rad/s

    % Takımyıldız parametreleri
    const_cfg = req.constellation;
    alt_km    = const_cfg.altitude_km;
    r_orb     = earth_radius_km + alt_km;
    omega_orb = sqrt(mu_km3_s2 / (r_orb ^ 3));

    inc_deg = 53.0;
    if isfield(const_cfg, 'inclination_deg') && ~isempty(const_cfg.inclination_deg)
        inc_deg = const_cfg.inclination_deg;
    end
    inc_rad = deg2rad(inc_deg);

    num_planes     = max(1, const_cfg.num_planes);
    sats_per_plane = max(1, const_cfg.sats_per_plane);
    total_sats     = num_planes * sats_per_plane;

    freq_hz      = const_cfg.carrier_freq_ghz * 1e9;
    lambda_m     = (c_km_s * 1e3) / freq_hz;
    tx_dbw       = const_cfg.tx_power_dbw;
    rx_gain_dbi  = const_cfg.rx_antenna_gain_dbi;
    noise_dbw    = -228.6 + 10 * log10(290.0) + 10 * log10(20e6);

    orbit_type = 'LEO';
    if isfield(const_cfg, 'orbit_type') && ~isempty(const_cfg.orbit_type)
        orbit_type = char(const_cfg.orbit_type);
    end

    % Senaryo parametreleri
    hysteresis_db = 3.0;
    if isfield(req, 'handover_hysteresis_db') && ~isempty(req.handover_hysteresis_db)
        hysteresis_db = req.handover_hysteresis_db;
    end

    rain_rate = 5.0;
    if isfield(req, 'rain_rate_mm_hr') && ~isempty(req.rain_rate_mm_hr)
        rain_rate = req.rain_rate_mm_hr;
    end

    dt_s  = req.time_step_sec;
    steps = 0:dt_s:req.duration_sec;

    % Kullanıcı listesini normalize et (struct dizisi veya hücre dizisi)
    if isfield(req, 'ground_users') && ~isempty(req.ground_users)
        raw_users = req.ground_users;
        if iscell(raw_users)
            num_users = numel(raw_users);
            users = cell2mat(raw_users(:));
        else
            users = raw_users;
            num_users = numel(users);
        end
    else
        error('NTN:InvalidContract', 'ground_users alani bos veya eksik.');
    end

    total_steps = numel(steps);
    n_total     = total_steps * num_users;

    ts_cell = cell(1, n_total);
    ts_idx  = 0;
    ho_cell = {};

    active_sat = strings(1, num_users);
    active_snr = NaN(1, num_users);

    for i = 1:total_steps
        t_sec = steps(i);
        theta_gmst = omega_earth * t_sec;
        R3_gmst = [ ...
            cos(theta_gmst),  sin(theta_gmst), 0; ...
           -sin(theta_gmst),  cos(theta_gmst), 0; ...
            0,                0,               1  ...
        ];

        for u = 1:num_users
            usr = users(u);

            % Koordinat alanlarını sözleşme v1.0.0 ile eşle
            if isfield(usr, 'lat_deg') && ~isempty(usr.lat_deg)
                lat_deg = usr.lat_deg;
            elseif isfield(usr, 'latitude_deg') && ~isempty(usr.latitude_deg)
                lat_deg = usr.latitude_deg;
            else
                error('NTN:MissingField', 'ground_users(%d) icin lat_deg veya latitude_deg bulunamadi.', u);
            end

            if isfield(usr, 'lon_deg') && ~isempty(usr.lon_deg)
                lon_deg = usr.lon_deg;
            elseif isfield(usr, 'longitude_deg') && ~isempty(usr.longitude_deg)
                lon_deg = usr.longitude_deg;
            else
                error('NTN:MissingField', 'ground_users(%d) icin lon_deg veya longitude_deg bulunamadi.', u);
            end

            lat_rad = deg2rad(lat_deg);
            lon_rad = deg2rad(lon_deg);

            u_ecef  = earth_radius_km * [ ...
                cos(lat_rad) * cos(lon_rad); ...
                cos(lat_rad) * sin(lon_rad); ...
                sin(lat_rad) ...
            ];
            up_unit = u_ecef / norm(u_ecef);

            best_elev    = -90.0;
            best_range   = r_orb;
            best_vel_los = 0.0;
            best_sat     = sprintf('%s-SAT-001', orbit_type);

            for s = 1:total_sats
                plane_idx = floor((s - 1) / sats_per_plane);
                sat_idx   = mod(s - 1, sats_per_plane);

                raan = 2 * pi * plane_idx / num_planes;
                nu   = 2 * pi * sat_idx / sats_per_plane + omega_orb * t_sec;

                R3_raan = [cos(raan), -sin(raan), 0; sin(raan), cos(raan), 0; 0, 0, 1];
                R1_inc  = [1, 0, 0; 0, cos(inc_rad), -sin(inc_rad); 0, sin(inc_rad), cos(inc_rad)];

                pos_orb = [r_orb * cos(nu); r_orb * sin(nu); 0];
                vel_orb = r_orb * omega_orb * [-sin(nu); cos(nu); 0];

                pos_ecef    = R3_gmst * (R3_raan * R1_inc * pos_orb);
                vel_eci_rot = R3_raan * R1_inc * vel_orb;
                vel_ecef    = R3_gmst * vel_eci_rot - cross([0; 0; omega_earth], pos_ecef);

                rho_vec  = pos_ecef - u_ecef;
                rho      = norm(rho_vec);
                los_unit = rho_vec / max(rho, 1e-6);

                elev_deg = rad2deg(asin(max(-1, min(1, dot(los_unit, up_unit)))));
                v_los    = dot(vel_ecef, los_unit);

                if elev_deg > best_elev
                    best_elev    = elev_deg;
                    best_range   = rho;
                    best_vel_los = v_los;
                    best_sat     = sprintf('%s-SAT-%03d', orbit_type, s);
                end
            end

            min_el = 10.0;
            if isfield(usr, 'min_elevation_deg') && ~isempty(usr.min_elevation_deg)
                min_el = usr.min_elevation_deg;
            end
            is_cov = best_elev >= min_el;

            delay_ms    = (best_range / c_km_s) * 1000.0;
            doppler_khz = -(best_vel_los * 1e3 / (c_km_s * 1e3)) * freq_hz / 1e3;

            fspl_db     = 20.0 * log10(4.0 * pi * max(1000.0, best_range * 1000.0) / lambda_m);
            elev_factor = 1.0 / max(sin(deg2rad(max(best_elev, 5.0))), 0.08);
            rain_loss_db = (rain_rate ^ 0.72) * 0.18 * elev_factor;
            shadow_db   = 0.5 * randn();
            total_loss  = fspl_db + rain_loss_db + max(-1.0, shadow_db);

            rx_dbw = tx_dbw + rx_gain_dbi - total_loss;
            snr_db = rx_dbw - noise_dbw;

            ho_occurred  = false;
            prev_sat_val = '';
            if isfield(usr, 'user_id') && ~isempty(usr.user_id)
                uid_str = string(usr.user_id);
            else
                uid_str = sprintf("UE-%d", u);
            end

            % Histerezis tabanlı handover kontrolü
            if is_cov
                if strlength(active_sat(u)) == 0
                    active_sat(u) = string(best_sat);
                    active_snr(u) = snr_db;
                elseif active_sat(u) == string(best_sat)
                    active_snr(u) = snr_db;
                else
                    prev_snr_val = active_snr(u);
                    if isnan(prev_snr_val) || (snr_db - prev_snr_val) >= hysteresis_db
                        ho_occurred  = true;
                        prev_sat_val = char(active_sat(u));
                        ho_item = struct( ...
                            'time_sec', t_sec, ...
                            'user_id', char(uid_str), ...
                            'from_satellite_id', prev_sat_val, ...
                            'to_satellite_id', best_sat, ...
                            'reason', 'SNR hysteresis threshold exceeded', ...
                            'snr_before_db', round(prev_snr_val, 2), ...
                            'snr_after_db', round(snr_db, 2) ...
                        );
                        ho_cell{end+1} = ho_item; %#ok<AGROW>
                        active_sat(u) = string(best_sat);
                        active_snr(u) = snr_db;
                    end
                end
            else
                active_sat(u) = "";
                active_snr(u) = NaN;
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
            ts_idx = ts_idx + 1;
            ts_cell{ts_idx} = item;
        end
    end

    % Özet metrikler
    cov_count = 0;
    snr_arr    = zeros(1, max(1, n_total));
    delay_arr  = zeros(1, max(1, n_total));
    dop_arr    = zeros(1, max(1, n_total));

    for k = 1:n_total
        if ts_cell{k}.is_covered
            cov_count = cov_count + 1;
        end
        snr_arr(k)   = ts_cell{k}.snr_db;
        delay_arr(k) = ts_cell{k}.propagation_delay_ms;
        dop_arr(k)   = abs(ts_cell{k}.doppler_shift_khz);
    end

    summary_struct = struct( ...
        'coverage_ratio_percent', round((cov_count / max(1, n_total)) * 100.0, 2), ...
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

    scenario_hash = '';
    if isfield(req, 'scenario_hash') && ~isempty(req.scenario_hash)
        scenario_hash = char(req.scenario_hash);
    end

    out_struct = struct( ...
        'schema_version', req.schema_version, ...
        'engine_name', 'MATLAB-Engine', ...
        'engine_version', '1.1.0', ...
        'scenario_id', req.scenario_id, ...
        'scenario_hash', scenario_hash, ...
        'seed', seed_val, ...
        'executed_at_utc', char(datetime('now', 'TimeZone', 'UTC', 'Format', 'yyyy-MM-dd''T''HH:mm:ss''Z''')), ...
        'summary', summary_struct, ...
        'time_series', {ts_cell}, ...
        'handover_events', {ho_out}, ...
        'metadata', struct('source', 'run_ntn_simulation.m', 'orbit_frame', 'ECI->ECEF(GMST)') ...
    );

    fid = fopen(char(result_json_path), 'w');
    if fid == -1
        error('NTN:FileIO', 'Sonuc dosyasi acilamadi: %s', char(result_json_path));
    end
    fwrite(fid, jsonencode(out_struct, 'PrettyPrint', true), 'char');
    fclose(fid);
end