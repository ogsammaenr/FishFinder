# Proje Mimarisi ve Klasör Yapısı

Bu belge projenin güncel dosya yapısını, modül sorumluluklarını ve uçtan uca veri akışını tanımlar.
Yeni dosya, modül, konfigürasyon veya CLI komutu eklendiğinde bu dosya güncellenmelidir.

---

## 1. Güncel Klasör Haritası

```text
/workspace
├── AGENTS.md                           # Kök ajan giriş noktası (otomatik keşif -> docs/agents/AGENTS.md)
├── README.md                           # İnsan odaklı hızlı başlangıç belgesi
├── Makefile                            # Docker, JupyterLab, MLflow, TensorBoard, smoke-test hedefleri
├── Dockerfile                          # CPU / GPU (CUDA 12.6) Python 3.11 + uv konteyner tanımı
├── compose.yaml                        # Docker Compose servisleri (dev, dev-gpu, jupyter, mlflow, tensorboard)
├── pyproject.toml                      # Bağımlılık tanımları (uv ile yönetilir)
├── uv.lock                             # Kilitli bağımlılık sürüm grafiği
├── .env.example                        # Gerekli ortam değişkeni şablonu (.env gitignore'dadır)
│
├── .agents/                            # Antigravity yaşam döngüsü kancaları ve beceriler (otomatik keşfedilir)
│   ├── hooks.json                      # SessionStart, PreToolUse ve Stop kanca yapılandırması
│   ├── hooks/
│   │   ├── session_start.py            # Oturum başında PROGRESS.md + Git dal durumunu enjekte eder
│   │   ├── pre_tool_git_guard.py       # .env/data stage, force push, reset --hard engeller; git push'ta onay ister
│   │   └── stop_docs_guard.py          # Durmadan önce docs/agents/ senkronizasyonunu ve main dalı hijyenini kontrol eder
│   └── skills/
│       └── git-workflow/
│           └── SKILL.md                # Branch-per-feature, kontrollü commit ve PR sonrası dal temizliği rehberi
│
├── configs/                            # Tüm deneysel ve coğrafi ayarlar (hardcode yasak)
│   ├── aoi.yaml                        # Coğrafi kutular (mediterranean, eastern_pacific, eastern_atlantic, aegean_med_tr) ve habitat sınırları
│   ├── datasets.yaml                   # Tür taksonomisi, GBIF/OBIS ayarları, temizleme eşikleri, Copernicus dataset ID'leri
│   └── train.yaml                      # Pseudo-absence, Spatial CV, model hiperparametreleri, MLflow ve çıkarım ayarları
│
├── docs/agents/                        # Ajan yönetişim ve proje hafıza klasörü
│   ├── AGENTS.md                       # Ana ajan yönlendirici
│   ├── ARCHITECTURE.md                 # Bu dosya (yapı ve modül sorumlulukları)
│   ├── PROGRESS.md                     # Canlı aşama durumu ve doğrulanmış metrikler
│   ├── GUARDRAILS.md                   # Kesin yasaklar ve teknik tuzaklar
│   ├── DATA_CONTRACTS.md               # Veri şemaları ve dosya kontratları
│   └── DECISIONS.md                    # Mimari karar kayıtları (ADR)
│
├── src/balik_tahmin/                   # Ana Python paketi (/opt/venv/.../balik_tahmin.pth ile import edilir)
│   ├── __init__.py                     # Paket sürümü
│   ├── config.py                       # YAML/ortam değişkeni yükleyicileri, BoundingBox, ProjectPaths
│   ├── cli.py                          # `python -m balik_tahmin.cli` komut satırı arayüzü
│   ├── data/
│   │   ├── fetch_occurrences.py        # [AKTİF] GBIF (pygbif) + OBIS (pyobis) çekici, normalizasyon ve tekilleştirme
│   │   ├── clean_occurrences.py        # [AKTİF] Koordinat/belirsizlik/yıl filtresi ve H3 (res 8) seyreltme
│   │   ├── fetch_copernicus.py         # [HAZIR İSKELET] copernicusmarine subset indirici
│   │   └── pseudo_absence.py           # [PLANLI - Aşama 2] Target-group (Sparidae) + kıyı arka plan üretici
│   ├── features/
│   │   ├── env_extractor.py            # [PLANLI - Aşama 3] xarray ile (lat, lon, time) çevresel değişken eşleştirme
│   │   └── spatial_features.py         # [KISMİ - Aşama 3] Döngüsel zaman (hazır) + batimetri/eğim/kıyı mesafesi (planlı)
│   ├── models/
│   │   ├── cv.py                       # [HAZIR - Aşama 4] H3 tabanlı Spatial Block Cross-Validation
│   │   ├── train.py                    # [PLANLI - Aşama 4] LightGBM / XGBoost / CatBoost + Optuna + MLflow
│   │   └── evaluate.py                 # [PLANLI - Aşama 4] ROC-AUC, PR-AUC, TSS, Boyce Index, SHAP
│   └── inference/
│       ├── predict_grid.py             # [PLANLI - Aşama 5] Ege/Akdeniz kıyı ızgarasında olasılık ve Top-K koordinat tahmini
│       └── map_export.py               # [PLANLI - Aşama 5] Folium interaktif harita ve GeoJSON/CSV çıktısı
│
├── data/                               # (.gitignore içinde — repoya commit edilmez)
│   ├── raw/occurrences/                # Ham & birleştirilmiş GBIF/OBIS Parquet dosyaları + fetch_summary.json
│   ├── raw/copernicus/                 # İndirilen Copernicus NetCDF/Zarr alt kümeleri
│   ├── interim/                        # Temizlenmiş gözlemler ve pseudo-absence tabloları
│   ├── processed/                      # Çevresel özelliklerle zenginleştirilmiş eğitim/test tabloları
│   └── predictions/                    # Tarih bazlı Top-K koordinatlar ve Folium HTML haritaları
│
├── scripts/                            # Bağımsız doğrulama ve yardımcı araçlar
│   └── check_docs_sync.py              # docs/agents/ yapı, link, CLI ve .gitignore senkronizasyon doğrulayıcısı
│
├── notebooks/                          # Keşifsel veri analizi (EDA) ve teşhis notebook'ları
│   └── README.md
└── tests/                              # Birim ve bütünlük testleri (`python3 -m unittest discover -s tests`)
    ├── test_occurrences.py             # Konfigürasyon, normalizasyon, tekilleştirme, temizleme, NA güvenliği testleri
    └── test_docs_sync.py               # Doküman senkronizasyonu ve SessionStart/Stop hook kontrat testleri
```

---

## 2. Veri Akışı (Pipeline)

```text
[GBIF + OBIS API]
      │  (cli: fetch-occurrences)
      ▼
data/raw/occurrences/mirmir_occurrences_merged.parquet
      │  (cli: clean-occurrences)
      ▼
data/interim/mirmir_occurrences_clean.parquet
      │
      ├──► (+ Target-Group Sparidae + Kıyı Arka Plan -> pseudo_absence.py)
      │
      ├──► (+ Copernicus PHY/BGC/WAV + Batimetri -> fetch_copernicus.py & env_extractor.py)
      ▼
data/processed/training_dataset.parquet
      │  (Spatial Block CV -> cv.py, train.py, evaluate.py, MLflow)
      ▼
models/ & mlruns/
      │  (Copernicus Forecast/Tarih Izgarası -> predict_grid.py & map_export.py)
      ▼
data/predictions/ (Top-K koordinat CSV/GeoJSON + Folium HTML harita)
```

---

## 3. Paket Kurulumu ve CLI Komutları

- Paket `/opt/venv/lib/python3.11/site-packages/balik_tahmin.pth` üzerinden `/workspace/src` yoluna bağlıdır. Konteyner yeniden oluşturulduğunda bu dosya sıfırlanırsa komutları `PYTHONPATH=src` ile çalıştırın veya `.pth` dosyasını yeniden yazın.
- Güncel CLI komutları:
  - `python -m balik_tahmin.cli check-env`
  - `python -m balik_tahmin.cli fetch-occurrences [--regions ...] [--sources gbif obis]`
  - `python -m balik_tahmin.cli clean-occurrences`
