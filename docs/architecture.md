# NTN Simülasyon Platformu — Mimari Dokümantasyon (2209B)

## 1. C4 Modeli (Özet)
- **Context (L1):** Kullanıcı tarayıcı üzerinden NTN Simülasyon Stüdyosu'na bağlanır; LEO/MEO senaryoları çalıştırır, telemetri görüntüler ve yerel çıktı üretir.
- **Container (L2):**
  - **Web / API Katmanı:** FastAPI + Uvicorn (`app/presentation/api.py`) ve statik dashboard (`app/presentation/static/index.html`).
  - **Uygulama & Eşzamanlılık:** Asenkron iş kuyruğu ve olay yayınlama (ilerleme, handover, tamamlanma).
  - **Port / Adapter Katmanı:** `MatlabEngineAdapter` (sözleşme v1.0.0 doğrulama ve özet normalizasyonu) + Mock motor.
  - **Hesap & Depo Katmanı:** MATLAB benzetim betikleri (`matlab_engine/run_ntn_simulation.m`), JSON/MAT artefaktları ve koşu kayıtları.

## 2. 4+1 Mimari Görünümler
- **Logical:** Senaryo yapılandırma, motor adaptörü, depo ve rapor şablonu bileşenleri.
- **Process:** Kuyruk tabanlı asenkron yürütme; UI ana iş parçacığını bloklamadan olay akışı.
- **Development:** Katmanlı paket yapısı, `pytest` sözleşme/determinizm testleri, sürüm kontrollü JSON şeması (`v1.0.0`).
- **Physical:** Yerel Windows geliştirme ortamı (`.venv`, Uvicorn, MATLAB Engine/Runtime).
- **Scenarios:** Deterministik `seed` koşusu, mock fallback doğrulaması ve LEO/MEO handover senaryosu.

## 3. Trade-off Tablosu
| Karar Alanı | Seçenek A | Seçenek B | Seçim ve Gerekçe |
| :--- | :--- | :--- | :--- |
| Motor Entegrasyonu | Doğrudan MATLAB çağrısı | Port/Adapter + Mock | MATLAB olmadan test edilebilirlik ve izole bakım |
| Koşu Modeli | Senkron HTTP | Asenkron kuyruk + olay | Ağır yörünge/kanal hesaplarında arayüz akıcılığı |
| Veri Sözleşmesi | Serbest JSON | Sürümlü şema (`v1.0.0`) + normalizasyon | Oran/SNR ölçek ve eksik alan hatalarını önleme |

## 4. Tasarım Kalıpları Eşlemesi
- **Adapter:** `app/adapters/matlab_engine_adapter.py`
- **Builder / Strategy / Template Method / Command / Observer:** İlgili modüller ve testlerdeki sorumluluk ayrımıyla dokümante edilmiştir.
