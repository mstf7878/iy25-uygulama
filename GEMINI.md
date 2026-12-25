# iy25-uygulama — Proje Kuralları

- Bu depo GitHub Pages üzerinden yayınlanan şifreli web uygulamasıdır (`https://mstf7878.github.io/iy25-uygulama/`).
- **Güvenlik (Zorunlu):** Açık `data.json` dosyasını asla repoya koyma. Tüm maç verisi yalnızca `SITE_PASSWORD` GitHub Secret'ı ile AES-256-GCM şifrelenmiş `data.enc.json` olarak tutulur. Şifre, token, e-posta veya kişisel Drive linki bu depoya asla yazılmaz.
- **Kapsam & UI:** Tüm günler (Pazartesi–Pazar) ve tüm saatler serbestçe filtrelenebilmeli; Cumartesi 17:57 kısıtı yoktur.
- **Oran doğruluğu:** `update_data.py` yalnızca standart oranları kullanır — İY 2.5 Üst (`Nesine MTID=15 SOV=2.5 MS=1 N=2`) ve MS 4.5 Üst (`Nesine MTID=155 SOV=4.5 MS=1 N=2`), Kral Oran hariçtir.
