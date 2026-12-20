# 4+1 Mimari Görünümler

## 1. Mantıksal Görünüm (Logical View)
- Sorumluluklar `domain`, `ports`, `adapters`, `patterns`, `application` ve `presentation` paketlerine ayrılmıştır.
- `Builder`, `Strategy` (takımyıldız ve kanal modeli), `Command`, `Observer` ve `Template Method` kalıpları açık arayüzlerle birbirine bağlanmıştır.

## 2. Süreç Görünümü (Process View)
- HTTP `POST /api/simulations/run` isteği işi `AsyncSimulationJobQueue` kuyruğuna bırakıp anında `job_id` döner.
- Arka plandaki işçi iş parçacığı (worker thread) simülasyonu çalıştırır, `progress` ve `handover` olaylarını `SimulationEventBus` üzerinden yayınlar ve sonucu diske kaydeder.

## 3. Geliştirme Görünümü (Development View)
- Modüller bağımsız test edilebilir yapıdadır (`tests/test_contract.py`, `tests/test_mock_engine.py`, `tests/test_patterns_and_queue.py`, `tests/test_reporting_and_builder.py`).
- `pytest` ile deterministik tekrarlanabilirlik, rapor üretimi ve kuyruk/olay akışı otomatik doğrulanır.

## 4. Fiziksel Görünüm (Physical View)
- Yerel iş istasyonunda Python (`.venv`, FastAPI/Uvicorn) ve isteğe bağlı MATLAB çalışma ortamı birlikte veya `MockNTNEngineAdapter` ile tek başına çalışır; simülasyon çıktıları `data/runs/` dizininde saklanır.

## +1. Senaryolar (Scenarios)
- **Senaryo A (MATLAB Yokken Test):** Araştırmacı Mock motor seçerek LEO/MEO karşılaştırması yapar ve MD/HTML rapor alır.
- **Senaryo B (Tekrarlanabilirlik):** Aynı senaryo ve aynı `seed` ile iki koşu yapılır; `scenario_hash` ve özet metriklerin birebir aynı olduğu doğrulanır.
- **Senaryo C (MATLAB Entegrasyonu):** `MatlabEngineAdapter`, sürümlü JSON sözleşmesiyle `run_ntn_simulation.m` betiğini tetikler.