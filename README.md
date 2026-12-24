# 🔒 İY 2.5 Üst Oran Eşleştirici (Şifreli Web Uygulaması)

Yalnızca şifreyi bilen kişinin girebildiği, **her gün ve her saat** özgürce filtrelenebilen mobil/tablet uyumlu İY 2.5 Üst oran eşleştirici.

- **Canlı adres:** https://mstf7878.github.io/iy25-uygulama/
- **Gerçek Güvenlik:** Maç verileri `SITE_PASSWORD` GitHub Secret'ı ile **AES-256-GCM + PBKDF2-SHA256** şifrelenerek `data.enc.json` olarak saklanır. Şifresiz hiçbir veri okunamaz.
- **Otomatik Güncelleme:** Her gün her **30 dakikada bir** tüm bülten otomatik yenilenir.

## Tek Seferlik Şifre Kurulumu
1. Bu repoda **Settings → Secrets and variables → Actions → New repository secret** aç.
2. `SITE_PASSWORD` adıyla kendi belirlediğin şifreyi ekle.
3. *(İsteğe bağlı)* `DEFAULT_ODDS` adıyla varsayılan oranlarını ekleyebilirsin (ör. `6.06 8.75 5.75 3.22`) — bunlar da şifreli paketin içine girer.
4. **Actions → Bülten Verisini Güncelle (Şifreli) → Run workflow** butonuna 1 kez bas.
