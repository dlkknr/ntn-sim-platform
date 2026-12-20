# ADR-003: Asenkron İş Kuyruğu, Command ve Observer (EventBus) ile Canlı İzleme

- **Durum:** Kabul Edildi
- **Bağlam:** Simülasyon işleri kuyrukta bekleyebilir, adım adım ilerleyebilir ve çalışma sırasında uydu handover olayları üretebilir.
- **Karar:** Her simülasyon işi `RunSimulationCommand` olarak modellenmiş, `AsyncSimulationJobQueue` ile arka planda yürütülmüş ve ilerleme/handover/tamamlanma bildirimleri `SimulationEventBus` (Observer / Pub-Sub) üzerinden yayınlanmıştır.
- **Sonuçlar:**
  - *Olumlu:* API yanıtları gecikmez; arayüz ilerleme çubuğunu, olay günlüğünü ve handover bildirimlerini gerçek zamanlıya yakın güncelleyebilir.
  - *Olumsuz:* Tek süreçli bellek içi kuyruk/olay yapısı yatay ölçeklemede harici broker/worker gerektirir.