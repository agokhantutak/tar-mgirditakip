# Tarım Yönetim V2

Streamlit tabanlı, telefondan tarayıcıyla erişilebilen çiftlik yönetim prototipi.

## GitHub + Streamlit Community Cloud ile test etme

1. GitHub'da yeni bir repository oluştur. Örnek ad: `tarim-yonetim-v2`. Test için Public seçebilirsin; gerçek çiftlik kayıtlarını veya özel verileri bu depoya koyma.
2. Bu klasördeki dosyaları ZIP olarak değil, tek tek repository'nin kök dizinine yükle: `app.py`, `requirements.txt`, `README.md`, `AUDIT_2026.md`, `.gitignore`.
3. GitHub'da `https://share.streamlit.io/` adresini aç ve GitHub hesabınla giriş yap.
4. **Create app** seçeneğine bas. Repository olarak `tarim-yonetim-v2` (kendi verdiğin adı), branch olarak `main`, main file path olarak `app.py` seç.
5. **Deploy** seç. İlk kurulum birkaç dakika sürebilir. Uygulama açılınca oluşan `*.streamlit.app` bağlantısını telefonda da açabilirsin.
6. Bir hata çıkarsa Streamlit sayfasındaki **Manage app → Logs** bölümündeki kırmızı hata metnini kopyala.

## Önemli veri güvenliği uyarısı

Bu prototip SQLite veritabanını uygulama dosyalarının bulunduğu klasöre yazar. Streamlit Community Cloud ortamında dosya sistemi kalıcı veri saklama garantisi vermez; yeniden dağıtım veya yeniden başlatma sonrası kayıtlar kaybolabilir. İlk testte yalnızca sahte/veri örnekleri kullan. Gerçek kayıtlar için kalıcı harici veritabanı, kimlik doğrulama, yedekleme ve erişim denetimi kurulmalıdır. GitHub deposuna veritabanı, şifre, API anahtarı veya gerçek çiftlik/müşteri verisi yükleme.

## Yerelde çalıştırma

Python 3.10 veya üzeri önerilir:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Telefondan aynı Wi-Fi üzerinden denemek için:

```bash
streamlit run app.py --server.address 0.0.0.0
```

Ardından telefonda `http://BILGISAYAR_IP:8501` adresini aç. Bu yöntem internetten erişim sağlamaz.

## Alan birimi

Bu uygulama kullanıcının 2026 Excel dosyasındaki özel kabulü korur: **1 dönüm = 2.500 m²**. Tapu/ÇKS verileriyle karşılaştırırken birimleri ayrıca kontrol et.

## Kapsam ve sınırlamalar

Bu bir prototiptir; resmi muhasebe/vergi yazılımı değildir. Yayına almadan önce işlevsel test, güvenlik incelemesi, veri düzenleme/silme akışları, kalıcı depolama ve yedekleme eklenmelidir. `AUDIT_2026.md` dosyasındaki bulgular Excel'i otomatik düzeltmez; belgeyle doğrulanmalıdır.
