# ADR-002: Sürümlü Veri Sözleşmesi (v1.0.0), Seed ve Deterministik Scenario Hash

- **Durum:** Kabul Edildi
- **Bağlam:** Simülasyon girdilerinin ve çıktılarının farklı çalıştırmalar ve motorlar arasında doğrulanabilir, tekrarlanabilir ve sürüm kontrollü olması gerekmektedir.
- **Karar:** Tüm istek ve sonuç yapıları `schema_version = "1.0.0"` ile doğrulanır; `seed` değeri açıkça taşınır ve senaryo parametrelerinden deterministik `scenario_hash` hesaplanır.
- **Sonuçlar:**
  - *Olumlu:* Aynı girdi ve seed ile yapılan koşular eşleştirilebilir; bozuk veya eksik çıktılar erken aşamada yakalanır.
  - *Olumsuz:* Sözleşme alanlarında kırıcı değişiklikler yeni şema sürümü gerektirir.