# ADR-001: Katmanlı Mimari ve MATLAB Adapter
- **Durum:** Kabul Edildi
- **Bağlam:** MATLAB bağımlılığı doğrudan sunum/domain katmanına sızdığında test edilebilirlik düşer.
- **Karar:** Motor erişimi `MatlabEngineAdapter` arkasında izole edildi; testlerde Mock motor ile çalışılabilir.
- **Sonuç:** `pytest` ile hızlı doğrulama sağlanır; adaptör katmanı tek bakım noktası olur.
