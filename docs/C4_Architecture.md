# C4 Mimari Diyagramları — NTN Simülasyon Stüdyosu (LEO / MEO)

Bu doküman, **LEO / MEO NTN Simülasyon Stüdyosu**nun mimarisini C4 modelinin **Level 1 (System Context)**, **Level 2 (Container)** ve **Level 3 (Component)** seviyelerinde tanımlar.

---

## Level 1 — System Context

Kullanıcı (araştırmacı/öğrenci/değerlendirici) tarayıcı üzerinden web arayüzüne erişir; sistem senaryoları asenkron olarak kuyruğa alır, fizik hesaplarını **Mock Motor** veya **MATLAB (`run_ntn_simulation.m`)** üzerinden yürütür ve sonuçları kalıcı olarak saklayıp raporlar.

```mermaid
C4Context
  title System Context — NTN Simülasyon Stüdyosu

  Person(user, "Kullanıcı / Değerlendirici", "LEO/MEO senaryoları tanımlar, simülasyon başlatır, telemetri ve raporları inceler.")
  System(ntn_platform, "NTN Simülasyon Stüdyosu", "Senaryo kurma, asenkron iş kuyruğu, olay yayını, kalıcı kayıt ve rapor üretimi sağlar.")
  System_Ext(matlab_runtime, "MATLAB Çalışma Zamanı", "run_ntn_simulation.m ile yörünge/kanal/SNR/gecikme/Doppler/handover hesaplar ve JSON/MAT üretir.")
  System_Ext(fs_storage, "Dosya Sistemi / Kalıcı Depo", "data/runs altında JSON/SQLite kayıtlarını ve data/matlab_artifacts altında MAT/JSON çıktılarını saklar.")

  Rel(user, ntn_platform, "Senaryo gönderir, kuyruk/olay izler, grafik ve MD/HTML rapor alır", "HTTP / JSON")
  Rel(ntn_platform, matlab_runtime, "İstek JSON'u iletir, çıktı JSON/MAT okur", "CLI (-batch) & Dosya")
  Rel(ntn_platform, fs_storage, "Koşu kayıtlarını ve artefaktları okur/yazar", "Disk I/O")