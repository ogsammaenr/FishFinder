---
description: "Balik-Tahmin projesi için ana ajan rehberi, yönlendirme haritası ve güncelleme kuralları"
---

# AGENTS.md — Balık Tahmin Projesi Ajan Rehberi

Bu klasör (`docs/agents/`), **Balık Tahmin (*Lithognathus mormyrus* / Mırmır SDM)** projesinde çalışan tüm yapay zeka ajanları için tek gerçeklik kaynağıdır (**Single Source of Truth**).

Herhangi bir kod, konfigürasyon, veri hattı veya model değişikliğine başlamadan önce ilgili dokümanları okuyun ve görev bitiminde mutlaka güncelleyin.

---

## Doküman Haritası (Ne Zaman Hangisini Okumalısın?)

| Dosya | İçerik | Ne Zaman Okunmalı? | Ne Zaman Güncellenmeli? |
| :--- | :--- | :--- | :--- |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | Klasör yapısı, modül sorumlulukları, veri akışı, CLI komutları | Yeni dosya/modül eklemeden veya mimari değişiklik yapmadan önce | Klasör/dosya eklendiğinde, silindiğinde, taşındığında veya CLI değiştiğinde |
| [PROGRESS.md](./PROGRESS.md) | Aşama bazlı ilerleme, doğrulanmış veri/model metrikleri, açık kararlar | Her yeni oturum/görev başında | Her aşama, veri çekimi, deney veya kilometre taşı tamamlandığında |
| [GUARDRAILS.md](./GUARDRAILS.md) | Kesin yasaklar, alan bilimi kısıtları, bilinen kütüphane tuzakları | Kod yazmadan ve veri/model kararı almadan önce | Yeni bir kritik hata, API tuzağı veya güvenlik/kalite kuralı keşfedildiğinde |
| [DATA_CONTRACTS.md](./DATA_CONTRACTS.md) | Parquet şemaları, kolon tipleri, AOI sınırları, H3/Copernicus sözleşmeleri | Veri okuyucu, özellik çıkarıcı veya eğitim kodu yazmadan önce | Yeni veri seti, kolon, AOI bölgesi veya Copernicus ürünü eklendiğinde |
| [DECISIONS.md](./DECISIONS.md) | Mimari Karar Kayıtları (ADR) — kararların *nedenleri* | Mevcut bir tasarımı değiştirmeyi düşünmeden önce | **Nadir:** Yalnızca alternatifli ve geri dönüşü maliyetli mimari/bilimsel kararlarda (maks. 4–5 satır) |

---

## Zorunlu Çalışma Protokolü

1. **Önce Oku, Sonra Değiştir:** Göreve başlamadan önce en azından [PROGRESS.md](./PROGRESS.md) ve [GUARDRAILS.md](./GUARDRAILS.md) dosyalarını kontrol edin.
2. **Mevcut Kararları Bozma:** [DECISIONS.md](./DECISIONS.md) içinde kayıtlı bir mimari kararı (ör. SDM yaklaşımı, Spatial Block CV, `src/` yerleşimi) kullanıcı açıkça istemedikçe tersine çevirmeyin.
3. **Kontratlara Uyum:** Yeni veri çıktıları ve mevcut Parquet dosyalarını okuyan modüller [DATA_CONTRACTS.md](./DATA_CONTRACTS.md) içindeki kolon isimlerine ve tiplerine uymalıdır.
4. **Doğrulama Şartı:** Kod değişikliği yaptıktan sonra ilgili testleri (`tests/`) çalıştırıp geçtiğini doğrulayın.
5. **Görev Bitiş Protokolü (Definition of Done):** Yanıtınızı bitirmeden önce şu 3 soruyu kontrol edin:
   - Yeni dosya/modül/CLI ekledim mi? → [ARCHITECTURE.md](./ARCHITECTURE.md) güncellendi mi?
   - Bir aşama ilerledi mi veya yeni veri/model metriği oluştu mu? → [PROGRESS.md](./PROGRESS.md) güncellendi mi?
   - Yeni şema veya teknik tuzak ortaya çıktı mı? → [DATA_CONTRACTS.md](./DATA_CONTRACTS.md) veya [GUARDRAILS.md](./GUARDRAILS.md) güncellendi mi?
   - Alternatifli ve geri dönüşü maliyetli **yeni bir mimari/bilimsel karar** alındı mı? → *Yalnızca bu durumda* [DECISIONS.md](./DECISIONS.md) içine kısa (4–5 satır) bir ADR ekle; rutin değişiklikleri yazma.
