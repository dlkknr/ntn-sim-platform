# ntn-sim-platform

MATLAB-Engine tabanlı NTN (Non-Terrestrial Networks) simülasyon çekirdeği ile Python doğrulama, raporlama ve sözleşme testlerini bir araya getiren platform.

## Mimari Özeti
- **Simülasyon Çekirdeği (`matlab_engine/`):** `run_ntn_simulation.m` (v1.1.0) — aktif SNR takipli histerezis handover mantığı.
- **Sözleşme ve Bütünlük:** JSON sözleşmesi (v1.0.0) ve SHA-256 doğrulaması.
- **Uygulama ve Raporlama (`app/`, `data/`, `docs/`):** Çalıştırma kuyrukları, rapor şablonları ve 2209-B diyagramları.
- **Testler (`tests/`):** `pytest` tabanlı sözleşme, determinizm ve raporlama testleri.

## Ortam Kurulumu
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install pytest
