# Proje İlerleme Durumu (PROGRESS)

**Son Güncelleme:** 2026-12-27  
**Aktif Aşama:** Aşama 1 tamamlandı → Aşama 2 (Copernicus Marine & Pseudo-Absence) öncesinde kapsam kararı bekleniyor.

---

## Aşama Panosu

| Aşama | Başlık | Durum | Özet / Çıktı |
| :---: | :--- | :---: | :--- |
| **0** | Ortam ve Altyapı | ✅ Tamamlandı | Docker (CPU/GPU), `pyproject.toml`, `uv.lock`, Copernicus & GBIF ortam değişkenleri doğrulandı. |
| **1** | Proje İskeleti + GBIF/OBIS Veri Çekimi | ✅ Tamamlandı | Modüler `src/balik_tahmin` kuruldu; GBIF+OBIS verileri çekildi, tekilleştirildi ve temizlendi. 4/4 birim testi geçti. |
| **1.5** | Ajan Yönetişim Klasörü, Hook & Git Akışı | ✅ Tamamlandı | `docs/agents/`, `.agents/hooks.json` (`SessionStart`/`PreToolUse`/`Stop`), `.agents/skills/git-workflow/SKILL.md`, `scripts/check_docs_sync.py` ve testler kuruldu. |
| **2** | Pseudo-Absence + Copernicus Marine Veri İndirme | ⏳ Sırada | Hedef grup (`Sparidae`) arka plan verisi + Copernicus PHY/BGC/WAV + batimetri indirme hattı. |
| **3** | Çevresel & Mekânsal Özellik Mühendisliği | ⬜ Planlı | `xarray` ile `(lat, lon, time)` eşleştirme, derinlik, dip eğimi, kıyı mesafesi, döngüsel zaman. |
| **4** | Spatial Block CV, Modelleme & SHAP | ⬜ Planlı | LightGBM / XGBoost / CatBoost + Optuna + MLflow + ROC-AUC / PR-AUC / TSS / Boyce Index / SHAP. |
| **5** | Ege/Akdeniz Izgara Tahmini & Harita Çıktısı | ⬜ Planlı | Tarih/Forecast bazlı uygunluk skorlama, Top-K `(lat, lon)` CSV/GeoJSON ve Folium HTML haritası. |

---

## Doğrulanmış Mevcut Veri Metrikleri (Aşama 1)

Kaynak: `data/raw/occurrences/fetch_summary.json`

- **Tür:** *Lithognathus mormyrus* (GBIF taxon key: `3VKQK`)
- **Bölge bazlı ham çekim:**
  - `mediterranean`: GBIF **4.285**, OBIS **2.572**
  - `eastern_pacific`: GBIF **0**, OBIS **0** *(doğal yaşam alanı değil)*
  - `eastern_atlantic`: GBIF **3.729**, OBIS **2.465** *(Batı Akdeniz örtüşmesi hariç 737 salt Atlantik kaydı)*
- **Birleştirilmiş & tekilleştirilmiş (`mirmir_occurrences_merged.parquet`):** **4.365** satır (`3.892` GBIF + `473` OBIS)
  - Tam tarih (`YYYY-MM-DD`): **4.178** kayıt
  - Derinlik bilgisi olan: **706** kayıt
  - Türkiye Ege+Akdeniz tahmin kutusunda (`aegean_med_tr`): **294** kayıt
- **Temizlenmiş & H3 res-8 seyreltilmiş (`mirmir_occurrences_clean.parquet`):** **3.694** satır (1990–2026)
  - Tam tarih (`YYYY-MM-DD`): **3.627** kayıt (%98,2)
  - Türkiye Ege+Akdeniz tahmin kutusunda (`aegean_med_tr`): **248** kayıt
  - Önde gelen ülkeler: `ES` (1.319), `GR` (574), `FR` (469), `IT` (307), `IL` (201), `HR` (180), `TR` (93), `CY` (29)

---

## Açık Kararlar (Aşama 2 Öncesi)

1. **Copernicus Ürün Kapsamı:**
   - **Seçenek A (Önerilen):** Yalnızca Akdeniz kayıtlarıyla (~3.000+ temiz kayıt) yüksek çözünürlüklü **Copernicus MEDSEA (~4.2 km)** ürünlerini kullanmak.
   - **Seçenek B:** Doğu Atlantik kayıtlarını da dahil ederek **Copernicus GLOBAL (~9 km)** ürünlerini kullanmak.
2. **GitHub Depo Ayarı (Kullanıcı Tarafı):** PR merge sonrası eski uzak dalların otomatik silinmesi için GitHub repo ayarlarında *Automatically delete head branches* seçeneğinin açılması önerilir.
