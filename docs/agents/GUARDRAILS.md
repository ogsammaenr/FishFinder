# Ajan Güvenlik ve Kalite Kuralları (GUARDRAILS)

Bu dosya, projede çalışan ajanların **kesinlikle yapmaması gereken** hataları, alan bilimi kısıtlarını ve proje sırasında keşfedilmiş teknik tuzakları içerir.

---

## 1. Güvenlik ve Gizli Bilgiler (ASLA İHLAL ETME)

- `.env` dosyasını **asla okuma, içeriğini ekrana/loga basma veya git'e ekleme**.
- `COPERNICUSMARINE_SERVICE_USERNAME`, `COPERNICUSMARINE_SERVICE_PASSWORD`, `GBIF_USER`, `GBIF_PWD`, `GBIF_EMAIL` değerlerini hiçbir zaman yazdırma; sadece varlıklarını `balik_tahmin.config.check_credentials()` üzerinden kontrol et.
- `data/`, `models/`, `mlruns/`, `runs/`, `*.parquet`, `*.nc`, `*.zarr` gibi büyük veri/model çıktılarını asla git'e ekleme (`.gitignore` içinde kök dizine sabitli `/data/`, `/models/`, `/mlruns/` kullanılmalıdır; aksi halde `src/balik_tahmin/data/` ve `src/balik_tahmin/models/` Python paketleri yanlışlıkla ignore edilir).

---

## 2. Deniz Ekolojisi ve ML Bilimi Kuralları

- **Doğrudan `(lat, lon)` regresyonu kurma:** Bu proje bir **Tür Dağılım Modellemesi (SDM / Habitat Suitability)** projesidir. Model, belirli bir `(hücre/koordinat, tarih)` için varlık olasılığı `P(varlık | çevre, zaman)` tahmin eder; koordinatlar olasılık haritasından Top-K olarak çıkarılır.
- **Rastgele train/test bölmesi yapma (Spatial Leakage yasağı):** Yakın koordinatlı gözlemler aynı su sıcaklığı/derinlik değerlerini paylaştığı için rastgele split skoru yapay olarak şişirir. Mutlaka `balik_tahmin.models.cv.spatial_block_splits` (H3 kaba blokları) ve/veya zamansal holdout kullan.
- **Mırmır (*Lithognathus mormyrus*) ekolojik sınırlarını koru:**
  - Kıyısal demersal (dip) türüdür; ağırlıklı **0–50 m**, üst sınır **~150 m** derinlikte yaşar. Derin açık deniz pikselleri (>150–200 m) habitat olarak elenmeli veya maskelenmelidir.
  - Doğal yaşam alanı **Akdeniz, Karadeniz, Doğu Atlantik ve GB Hint Okyanusu**'dur; Doğu Pasifik'te doğal olarak bulunmaz.
- **Presence-Only veriyi gerçek yokluk gibi ele alma:** GBIF/OBIS yalnızca varlık kaydı içerir. Negatif örnekler mutlaka **Target-Group Background (*Sparidae*)** + kıyı/derinlik kısıtlı pseudo-absence stratejisi ile üretilmelidir; rastgele açık deniz noktaları tek başına kullanılmamalıdır.
- **Kayıtların kara pikseline düşmesini kontrol et:** Kıyıya çok yakın gözlemler kaba (~4.2 km) Copernicus ızgarasında kara maskesine (`NaN`) denk gelebilir; `env_extractor.py` yazılırken yakın geçerli deniz pikseline kontrollü snapping (maks. mesafe eşiği ile) uygulanmalıdır.

---

## 3. Bilinen Kütüphane ve Kod Tuzakları

- **`pygbif` v0.7+ `name_backbone` şeması:** `species.name_backbone(scientificName=...)` kullanılmalıdır (pozisyonel argüman değil). Dönen yanıtta anahtar `usageKey` yerine `resp["usage"]["key"]` altındadır (ör. `'3VKQK'`). Her zaman `resolve_gbif_taxon_key()` yardımcı fonksiyonunu kullan.
- **Pandas `pd.NA` boolean tuzağı:** `Int64` / `string` nullable kolonlarda `val == ""` ifadesi `pd.NA` için `TypeError: boolean value of NA is ambiguous` fırlatır. Her zaman önce `pd.isna(val)` / `_is_missing(val)` kontrolü yap.
- **OBIS sıfır-kayıt sorguları:** `pyobis.occurrences.search(...).execute()` çağrısından önce `https://api.obis.org/v3/occurrence?size=1` ile `total` kontrolü yapılmalıdır; aksi halde 0 kayıt dönen bölgelerde hata/boş şema uyumsuzluğu oluşabilir.
- **Hardcoded parametre yasağı:** AOI sınırları, tür adı, derinlik limitleri, Copernicus `dataset_id` değerleri ve model hiperparametreleri kod içine gömülmez; `configs/*.yaml` dosyalarından okunur.
- **`pyproject.toml` ve `uv.lock` tutarlılığı:** Kullanıcı açıkça yeni bir kütüphane istemedikçe `pyproject.toml` bağımlılıklarını değiştirme (mevcut imaj tüm gerekli ML/GIS/denizcilik paketlerini zaten içerir).

---

## 4. Git ve Branch Disiplini

- **Yeni özellik / aşama = Yeni branch:** Yeni aşama, yeni özellik, deney (`exp/...`) veya çok dosyalı refactor işlerini doğrudan `main` üzerinde yapma; temiz `main`'den `feat/<kısa-ad>` dalı aç (ayrıntılar: `.agents/skills/git-workflow/SKILL.md`).
- **Ufak işlerde dal şişirme:** Tek dosya doküman/typo düzeltmesi veya 1–2 satırlık ufak fix için yeni branch gerekmez; mevcut dalda kal.
- **Sadece gerektiğinde yerel commit:** Her küçük düzenlemede commit atma; yalnızca mantıksal bir parça/aşama tamamlanıp testler + `check_docs_sync.py` geçtiğinde yerel commit at.
- **İzinsiz push / merge yasağı:** `git push`, `git push --force`, `git reset --hard` ve `main`'e otomatik merge yasaktır (`pre_tool_git_guard.py` ile de korunur). Push ve PR onayı her zaman kullanıcıdadır.

