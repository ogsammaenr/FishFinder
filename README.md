# Balık Tahmin — Mırmır (*Lithognathus mormyrus*) SDM Projesi

Ege ve Akdeniz kıyılarında mırmır balığı (*Lithognathus mormyrus*) için çevresel değişkenlere (Copernicus Marine) ve gözlem kayıtlarına (GBIF + OBIS) dayalı Tür Dağılım Modellemesi (Species Distribution Modeling — SDM) ve koordinat tahmin projesi.

## Proje Yapısı

```text
configs/                    # AOI bölgeleri, veri kaynakları ve eğitim ayarları (YAML)
data/                       # Ham, ara, işlenmiş veriler ve tahmin çıktıları (.gitignore'da)
  raw/occurrences/          # GBIF & OBIS Parquet çıktıları + fetch_summary.json
  raw/copernicus/           # Copernicus Marine NetCDF/Zarr alt kümeleri
  interim/                  # Temizlenmiş gözlemler ve pseudo-absence verisi
  processed/                # Özellik mühendisliği tamamlanmış eğitim tablosu
  predictions/              # Top-K koordinatlar (CSV/GeoJSON) ve Folium haritaları
src/balik_tahmin/
  config.py                 # YAML + ortam değişkeni ayar yükleyici
  cli.py                    # Pipeline CLI giriş noktası
  data/                     # GBIF/OBIS çekme, temizleme, pseudo-absence, Copernicus indirici
  features/                 # xarray çevresel eşleştirme, kıyı/batimetri, döngüsel zaman
  models/                   # Spatial Block CV, LightGBM/XGBoost/CatBoost + MLflow + SHAP
  inference/                # Ege/Akdeniz kıyı ızgarasında tahmin ve Folium harita çıktısı
notebooks/                  # Keşifsel veri analizi ve model teşhis notebook'ları
tests/                      # Birim testleri
```

## Hızlı Kullanım

```bash
# Ortam değişkenlerini ve tanımlı bölgeleri kontrol et
PYTHONPATH=src python -m balik_tahmin.cli check-env

# GBIF ve OBIS verilerini çek (Akdeniz, Doğu Pasifik, Doğu Atlantik)
PYTHONPATH=src python -m balik_tahmin.cli fetch-occurrences

# Belirli bölgeler için veri çek
PYTHONPATH=src python -m balik_tahmin.cli fetch-occurrences --regions mediterranean eastern_pacific

# Birleştirilmiş veriyi temizle ve H3 ile seyrelt
PYTHONPATH=src python -m balik_tahmin.cli clean-occurrences
```
