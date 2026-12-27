# Veri Kontratları ve Şemalar (DATA_CONTRACTS)

Bu belge, modüller arasındaki veri dosyalarının kolon isimlerini, tiplerini, coğrafi koordinat sistemini ve konfigürasyon sözleşmelerini tanımlar.

---

## 1. Koordinat Referans Sistemi ve Konfigürasyonlar

- **CRS:** Tüm koordinatlar **WGS84 (`EPSG:4326`)** ondalık derece (`decimal_latitude`, `decimal_longitude`) formatındadır.
- **AOI Bölgeleri (`configs/aoi.yaml`):**
  - `mediterranean`: `lon [-6.0, 37.0]`, `lat [30.0, 46.0]`
  - `eastern_pacific`: `lon [-140.0, -70.0]`, `lat [-56.0, 60.0]`
  - `eastern_atlantic`: `lon [-26.0, 20.0]`, `lat [-36.0, 50.0]`
  - `aegean_med_tr` *(tahmin hedef alanı)*: `lon [25.0, 36.5]`, `lat [35.0, 41.0]`
- **H3 Çözünürlük Sözleşmesi:**
  - Gözlem seyreltme (`clean_occurrences`): `h3_resolution = 8` (~0.74 km² hücre)
  - Tahmin / modelleme ızgarası (`aoi.yaml`): `h3_resolution = 7` (~5.16 km² hücre — Copernicus MEDSEA ~4.2 km çözünürlüğüyle uyumlu)
  - Spatial Block CV blokları (`train.yaml`): `block_h3_resolution = 4` (mekânsal otokorelasyonu kırmak için kaba blok)

---

## 2. Gözlem Verisi Şeması (`data/raw/occurrences/*.parquet`)

`fetch_occurrences.py` tarafından üretilen tüm ham ve birleştirilmiş Parquet dosyaları aşağıdaki standart şemaya uyar:

| Kolon | Tip | Açıklama |
| :--- | :--- | :--- |
| `source` | `string` | `"gbif"` veya `"obis"` |
| `source_record_id` | `string` | Kaynağın özgün kayıt kimliği (`gbifID` / OBIS `id`) |
| `occurrence_id` | `string` | Darwin Core `occurrenceID` (kaynaklar arası tekilleştirme anahtarı) |
| `query_region` | `string` | İlk sorgulanan bölge adı |
| `scientific_name` | `string` | Tür adı (`Lithognathus mormyrus`) |
| `decimal_latitude` | `float64` | Enlem (WGS84) |
| `decimal_longitude` | `float64` | Boylam (WGS84) |
| `coordinate_uncertainty_m` | `float64` | Koordinat belirsizliği (metre, `NaN` olabilir) |
| `event_date` | `string` | ISO tarih (`YYYY-MM-DD`, eksikse `YYYY-MM` veya `YYYY`) |
| `year`, `month`, `day` | `Int64` | Nullable tamsayı tarih bileşenleri |
| `depth_m` | `float64` | Derinlik (metre; yoksa `min`/`max` ortalaması, yoksa `NaN`) |
| `basis_of_record` | `string` | Gözlem türü (`HUMAN_OBSERVATION`, `PRESERVED_SPECIMEN`, vb.) |
| `dataset_name` | `string` | Kaynak veri seti adı veya anahtarı |
| `institution_code` | `string` | Kurum kodu |
| `country_code` | `string` | ISO-2 ülke kodu |
| `locality` | `string` | Yer / su kütlesi metni |
| `individual_count` | `float64` | Gözlemlenen birey sayısı |

### Ek Kolonlar (`mirmir_occurrences_merged.parquet`)
- `matched_regions` (`string`): Örtüşen bölgeler virgülle sıralı (ör. `"eastern_atlantic,mediterranean"`).
- `in_prediction_aoi` (`bool`): Kaydın `aegean_med_tr` kutusu içinde olup olmadığı.

### Ek Kolonlar (`data/interim/mirmir_occurrences_clean.parquet`)
- `h3_index` (`string`): `h3_resolution = 8` altıgen hücre ID'si (`(h3_index, event_date)` bazında tekilleştirilmiş).

---

## 3. Planlı Çevresel & Eğitim Şeması (`data/processed/training_dataset.parquet` — Aşama 3)

Aşama 3 tamamlandığında güncellenecek hedef kolonlar:
- **Hedef:** `presence` (`int8`: `1` = gözlem, `0` = pseudo-absence)
- **Dinamik Copernicus:** `thetao` (yüzey sıcaklığı), `bottomT` (dip sıcaklığı), `so` (tuzluluk), `current_speed`, `current_dir`, `chl` (klorofil-a), `o2` (çözünmüş oksijen), opsiyonel `VHM0` (dalga yüksekliği)
- **Statik Coğrafi:** `bathy_depth_m`, `seabed_slope`, `dist_to_coast_km`
- **Zamansal:** `doy_sin`, `doy_cos`, `month`
- **CV Grubu:** `cv_block_h3` (`h3_resolution = 4`)
