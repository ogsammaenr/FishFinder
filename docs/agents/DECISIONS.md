# Mimari Karar Kayıtları (DECISIONS / ADR)

Bu dosya projede alınan temel bilimsel ve mühendislik kararlarının **nedenlerini** kaydeder. Gelecekte çalışan ajanlar bu kararları kullanıcı onayı olmadan geri almamalıdır.

> **Sıkı Yazım Kuralı (Şişmeyi Önleme):**
> - **Ne zaman eklenir:** Yalnızca gerçek alternatifleri olan ve sonradan geri döndürmesi maliyetli **mimari veya bilimsel kararlar** (ör. SDM vs. regresyon, MEDSEA vs. GLOBAL ürün, Spatial CV stratejisi, model mimarisi).
> - **Ne zaman eklenmez:** Rutin görevler, bug fix'ler, küçük refactor'lar, hiperparametre denemeleri veya soru-cevaplar **asla** buraya yazılmaz.
> - **Boyut sınırı:** Her ADR en fazla **4–5 satır** (`Tarih`, `Karar`, `Gerekçe`) olmalıdır. Toplam kayıt **20 ADR** veya **~12 KB** sınırını aşarsa eski/geçersiz kararlar arşivlenir.

---

## ADR-001: Doğrudan Koordinat Regresyonu Yerine Tür Dağılım Modellemesi (SDM)
- **Tarih:** 2026-12-27
- **Karar:** Model doğrudan `(lat, lon)` regresyonu yerine `(hücre/koordinat, tarih) -> P(varlık | çevre, zaman)` ikili sınıflandırma / uygunluk skorlaması yapacaktır. Tahmin aşamasında kıyı ızgarasındaki en yüksek olasılıklı **Top-K koordinatlar** çıkarılacaktır.
- **Gerekçe:** Çok odaklı (multi-modal) kıyı habitatlarında doğrudan koordinat regresyonu ortalama alarak denizin ortasına anlamsız tek nokta üretir. SDM hem olasılık haritası hem de birden fazla yüksek olasılıklı avlak/habitat koordinatı sunar.

## ADR-002: Presence-Only Veride Target-Group Background (Sparidae) Stratejisi
- **Tarih:** 2026-12-27
- **Karar:** Negatif/arka plan örnekleri salt rastgele deniz noktaları yerine öncelikle aynı kıyı ekosisteminde gözlemlenen diğer *Sparidae* kayıtları + derinlik kısıtlı (0–150 m) kıyı arka planı karışımıyla üretilecektir.
- **Gerekçe:** GBIF/OBIS verileri gözlemci yoğunluğuna göre yanlıdır (ör. kolay erişilen koylarda fazla kayıt). Hedef grup arka planı bu gözlemci yanlılığını büyük ölçüde iptal eder.

## ADR-003: Mekânsal Sızıntıyı Önlemek İçin H3 Spatial Block CV
- **Tarih:** 2026-12-27
- **Karar:** Model değerlendirmesinde rastgele K-Fold yerine `h3_resolution = 4` blokları üzerinde `GroupKFold` (Spatial Block CV) ve son yıllar için zamansal holdout kullanılacaktır.
- **Gerekçe:** Yakın konum ve tarihlerdeki gözlemler aynı oşinografik koşulları paylaşır; rastgele bölme genelleme performansını yapay olarak şişirir.

## ADR-004: GBIF + OBIS Standardize Şema ve Çift Aşamalı Tekilleştirme
- **Tarih:** 2026-12-27
- **Karar:** GBIF ve OBIS çıktıları tek bir standart şemaya normalize edilir; önce `(source, source_record_id)` üzerinde bölge örtüşmeleri (`matched_regions` korunarak), ardından kaynaklar arası `occurrence_id` ve yuvarlanmış `(lat, lon, event_date)` üzerinde çift kayıtlar elenir.
- **Gerekçe:** GBIF ve OBIS birçok ortak veri setini (özellikle OBIS düğümlerini) aynalar; ayrıca Akdeniz ve Doğu Atlantik kutuları Batı Akdeniz'de örtüşür. Tekilleştirme olmadan aynı gözlem eğitim setinde 2–4 kez yer alır.

## ADR-005: `docs/agents/` Altında Modüler Ajan Dokümantasyonu + Kök `AGENTS.md` Giriş Noktası
- **Tarih:** 2026-12-27
- **Karar:** Tüm detaylı ajan dokümanları `docs/agents/` klasöründe konu bazlı `.md` dosyalarına bölünür; proje kökündeki `/workspace/AGENTS.md` ise Antigravity ve diğer kodlama ajanlarının otomatik keşfi için kısa bir yönlendirici olarak tutulur.
- **Gerekçe:** Tek bir dev dosya bağlam bütçesini (context budget) doldurur ve güncellenmesi zorlaşır. Modüler yapı progresif okuma (progressive disclosure) sağlar ve kök `AGENTS.md` sayesinde her oturumda otomatik olarak devreye girer.

## ADR-006: `SessionStart` / `Stop` Hook'ları + `check_docs_sync.py` ile Zorunlu Doküman Senkronizasyonu
- **Tarih:** 2026-12-27
- **Karar:** `.agents/hooks.json` üzerinden `SessionStart` (`session_start.py`) ve `Stop` (`stop_docs_guard.py`) kancaları ile `scripts/check_docs_sync.py` / `tests/test_docs_sync.py` testleri eklenmiştir.
- **Gerekçe:** Salt metin kuralları uzun görevlerde unutulabilir. `Stop` kancası yapısal sapmaları (eksik dosya/CLI/link) ve yeni kod düzenlemelerinden sonra güncellenmemiş dokümanları `continuationActive` korumasıyla sonsuz döngüye girmeden otomatik yakalar.

## ADR-007: Özellik Bazlı Branch Akışı ve `PreToolUse` Git Güvenlik Kapısı
- **Tarih:** 2026-12-27
- **Karar:** Yeni özellik/aşama/deneyler `main` yerine `feat/`/`exp/` dallarında geliştirilir, yalnızca tamamlanmış birimlerde yerel commit atılır ve `pre_tool_git_guard.py` ile `.env`/`data/` stage, `reset --hard` ve izinsiz `git push` engellenir.
- **Gerekçe:** `main` dalını kararlı tutar, ufak işlerde gereksiz dal kalabalığını önler ve ajanların kullanıcı onayı olmadan uzak repoya (GitHub) push atmasını veya gizli/büyük dosyaları git geçmişine sokmasını teknik olarak engeller.


