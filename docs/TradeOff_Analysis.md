# Mimari Ödünleşim (Trade-Off) Analizi

| Karar Alanı | Seçenek A | Seçenek B | Seçim ve Gerekçe |
| :--- | :--- | :--- | :--- |
| **Motor Bağlantısı** | Doğrudan MATLAB çağrısı | Port + Adapter (`Mock` + `MATLAB`) | **Seçenek B:** MATLAB olmadan test/geliştirme yapılabilmesi ve motorun izole kalması için seçildi; ek arayüz soyutlaması maliyeti getirir. |
| **Eşzamanlılık** | İstek içinde senkron bekleme | Arka plan iş kuyruğu + Observer | **Seçenek B:** Arayüzün donmasını önler ve canlı ilerleme/handover bildirimi sağlar; iş durumu takibi gerektirir. |
| **Kalıcılık Formatı** | İlişkisel veritabanı (SQLite/PostgreSQL) | Sürümlü JSON çalıştırma kayıtları | **Seçenek B:** Şema sürümü, `seed` ve `scenario_hash` ile okunabilir/denetlenebilir kayıt sağlar; çok yüksek eşzamanlı sorgularda indeksleme eklenebilir. |
| **Arayüz Teknolojisi** | Masaüstü (Tkinter/Qt) | Web (FastAPI + HTML/JS) | **Seçenek B:** Grafik, olay akışı ve rapor bağlantılarının tek arayüzde temiz sunulmasını sağlar; yerel sunucu başlatımı gerektirir. |# Mimari Trade-Off Analizi — NTN Simülasyon Stüdyosu

Bu doküman, sistem tasarımında verilen temel mimari kararların alternatifleriyle birlikte avantaj, dezavantaj ve tercih gerekçelerini özetler.

| Karar Alanı | Seçilen Yaklaşım | Alternatif Yaklaşım | Avantajlar | Dezavantajlar / Riskler | Neden Seçildi? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Fizik Motoru Entegrasyonu** | **Port & Adapter (`Mock` + `MATLAB`)** | Yalnızca MATLAB veya yalnızca Python Mock | MATLAB varken gerçek fizik/yörünge/`.mat` çıktısı alır; MATLAB yokken veya hızlı testte kesintisiz çalışır. | İki motorun şema (`v1.0.0`) ve metrik semantiğini uyumlu tutmak gerekir. | Akademik fizik doğruluğu ile geliştirme/test hızını birlikte sağlar. |
| **İş Yürütüm Modeli** | **Asenkron Kuyruk + Observer (`EventBus`)** | İstek içinde senkron bloklayıcı çalıştırma | MATLAB gibi saniyeler sürebilen işlerde HTTP zaman aşımını önler; canlı ilerleme ve handover olayı sunar. | İş durumu sorgulama (`polling`) ve olay sıralama yönetimi ekler. | Simülasyon süresince kullanıcıya canlı telemetri ve durum geri bildirimi verir. |
| **Senaryo & Rapor Üretimi** | **Builder + Template Method** | Doğrudan sözlük/metin birleştirme | Geçersiz parametreleri erken yakalar; MD ve HTML raporlarda tutarlı yapı sağlar. | Başlangıçta biraz daha fazla sınıf/modül yapısı gerektirir. | Bakımı kolay, genişletilebilir ve hataya dayanıklı bir çekirdek sunar. |
| **Tekrarlanabilirlik & Kayıt** | **Şema v1.0.0 + `seed` + `scenario_hash` + Repository** | Rastgele `seed` ve düz dosya çıktısı | Deneylerin tekrar üretilmesini, sürüm uyumunu ve geçmiş koşuların karşılaştırılmasını garanti eder. | Şema değişikliklerinde geriye dönük uyumluluk disiplini ister. | Bilimsel ve mühendislik açısından denetlenebilir sonuç üretir. |