# ADR-002: Asenkron İş Kuyruğu ve Olay Akışı
- **Durum:** Kabul Edildi
- **Bağlam:** Yörünge yayılımı ve kanal/handover hesapları senkron istekte zaman aşımı ve UI donması yaratır.
- **Karar:** Koşular kuyruğa alınır; `progress`, `handover` ve `job_completed` olayları ayrıştırılmış akışla yayınlanır.
- **Sonuç:** Arayüz yanıt vermeye devam eder, uzun koşular izlenebilir hale gelir.
