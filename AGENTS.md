---
description: "Balik-Tahmin projesi kök ajan kuralları — docs/agents/AGENTS.md yönlendiricisi"
---

# AGENTS.md — Balık Tahmin (Mırmır / *Lithognathus mormyrus* SDM)

Bu depo için tüm mimari, ilerleme, veri kontratı ve güvenlik kuralları **`docs/agents/`** klasöründe tutulur.

## Başlamadan Önce Oku
- **Ana Ajan Rehberi:** [docs/agents/AGENTS.md](docs/agents/AGENTS.md)
- **Güncel İlerleme & Metrikler:** [docs/agents/PROGRESS.md](docs/agents/PROGRESS.md)
- **Proje Yapısı & Modüller:** [docs/agents/ARCHITECTURE.md](docs/agents/ARCHITECTURE.md)
- **Kesin Yasaklar & Teknik Tuzaklar:** [docs/agents/GUARDRAILS.md](docs/agents/GUARDRAILS.md)
- **Veri Şemaları & Kontratlar:** [docs/agents/DATA_CONTRACTS.md](docs/agents/DATA_CONTRACTS.md)
- **Mimari Kararlar (ADR):** [docs/agents/DECISIONS.md](docs/agents/DECISIONS.md)

## Pazarlığa Kapalı Temel Kurallar
1. `.env` dosyasını ve kimlik bilgilerini asla okuma, yazdırma veya repoya ekleme; `data/`, `models/`, `mlruns/` çıktıları git dışında kalır.
2. Doğrudan `(lat, lon)` regresyonu kurma — bu bir **SDM (Habitat Suitability)** projesidir; doğrulamada rastgele split yerine **Spatial Block CV** kullan.
3. Parametreleri (AOI, tür, Copernicus `dataset_id`, hiperparametre) kod içine gömme; `configs/*.yaml` üzerinden yönet.
4. **Görev Bitiş Zorunluluğu:** Dosya/klasör, veri şeması, aşama durumu veya mimari karar değiştiren her görevin sonunda `docs/agents/` altındaki ilgili `.md` dosyalarını (`ARCHITECTURE.md`, `PROGRESS.md`, `DATA_CONTRACTS.md`, `DECISIONS.md`, `GUARDRAILS.md`) mutlaka güncelle.
