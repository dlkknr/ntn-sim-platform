# ADR-003: Sürüm Kontrollü Sözleşme (v1.0.0) ve KPI Normalizasyonu
- **Durum:** Kabul Edildi
- **Bağlam:** `coverage_ratio` (0-1 vs yüzde) ve `avg_snr_db` (eksik/`None` değerler) farklı kaynaklarda tutarsızlık üretebilir.
- **Karar:** Sözleşme `v1.0.0` ile sabitlendi; normalizasyon ve `-` fallback kuralları tanımlandı.
- **Sonuç:** Dashboard ve raporlarda tekrarlanabilir ve hatasız KPI gösterimi elde edildi.
