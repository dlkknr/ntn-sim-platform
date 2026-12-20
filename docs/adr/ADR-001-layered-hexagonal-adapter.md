# ADR-001: Katmanlı ve Port-Adapter (Hexagonal) Mimari ile Çift Simülasyon Motoru

- **Durum:** Kabul Edildi
- **Bağlam:** NTN (LEO/MEO) simülasyon platformunun hem gerçek MATLAB fizik motoru (`run_ntn_simulation.m`) ile çalışabilmesi hem de MATLAB'ın bulunmadığı veya hızlı birim testlerin koşulduğu ortamlarda bağımsız çalışabilmesi gerekmektedir.
- **Karar:** İş kuralları ve veri sözleşmeleri (`domain`, `ports`, `patterns`) dış adaptörlerden izole edilmiştir. `SimulationEnginePort` arayüzü altında `MockNTNEngineAdapter` ve `MatlabEngineAdapter` uygulanmıştır.
- **Sonuçlar:**
  - *Olumlu:* Motor değişimi iş mantığını ve API sözleşmesini bozmaz; `.mat` ve `.json` artefaktları izlenebilir biçimde saklanır.
  - *Olumsuz:* Yeni bir motor veya kanal metriği eklendiğinde port/sözleşme ve her iki adaptörde tutarlılık sağlanmalıdır.