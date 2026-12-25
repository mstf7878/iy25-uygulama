# 🔒 Oran Eşleştirici · İY 2.5 Üst & MS 4.5 Üst (Şifreli Web Uygulaması)

Yalnızca şifreyi bilen kişinin girebildiği, **her gün ve her saat** özgürce filtrelenebilen mobil/tablet uyumlu **İY 2.5 Üst** ve **MS 4.5 Üst** oran eşleştirici.

- **Canlı adres:** https://mstf7878.github.io/iy25-uygulama/
- **Gerçek Güvenlik:** Maç verileri `SITE_PASSWORD` GitHub Secret'ı ile **AES-256-GCM + PBKDF2-SHA256** şifrelenerek `data.enc.json` olarak saklanır. Şifresiz hiçbir veri okunamaz.
- **Otomatik Güncelleme:** Her gün her **30 dakikada bir** tüm bülten otomatik yenilenir.

## Şifre & Varsayılan Oran Kurulumu
1. Bu repoda **Settings → Secrets and variables → Actions → New repository secret** aç.
2. `SITE_PASSWORD` adıyla kendi belirlediğin şifreyi ekle.
3. *(İsteğe bağlı)* Varsayılan oranlarını şifreli pakete gömmek için:
   - `DEFAULT_ODDS`: İY 2.5 Üst varsayılan oranların (ör. `3.40 5.80`)
   - `DEFAULT_ODDS_45`: MS 4.5 Üst varsayılan oranların (ör. `4.10 5.20`)
4. **Actions → Bülten Verisini Güncelle (Şifreli) → Run workflow** butonuna 1 kez bas.
