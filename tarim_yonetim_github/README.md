# Tarım Yönetim V2.1

Telefon tarayıcısında kullanılmak üzere Streamlit ile hazırlanmış çiftlik yönetimi prototipi.

## Bu sürümde
- Tarla/sezon kayıtları; alan dönüşümü **1 dönüm = 2.500 m²**
- Gider, gelir, yatırım ve destek kayıtları
- İşlem için **Peşin / Vade / Cari** ödeme şekli; Vade/Cari seçilince vade tarihi
- Özet panelde açık Vade/Cari borçları: vade tarihi, karşı taraf, toplam tutar, ödenen ve kalan bakiye
- Günlük tarımsal faaliyet: işçilik saati, makine saati, yakıt, su ve sulama saati
- Özet panelde basit kâr, toplam çalışma saati, yakıt tüketimi ve sulama saati
- Hasat/stok, satış/tahsilat, varlıklar, veri kalitesi kontrolleri, 2026 Excel denetim notları ve CSV dışa aktarma
- Sol menüde kutucuk görünümü ve mobil kullanıma uygun düzen

## Yerel çalıştırma
Python 3.10+ önerilir. Proje klasöründe:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Community Cloud
1. Bu klasördeki dosyaları GitHub deposunun kök dizinine yükleyin (`app.py`, `requirements.txt`, `README.md`, `AUDIT_2026.md`, `.gitignore`).
2. https://share.streamlit.io/ adresinden **Create app** seçin.
3. Depo ve `main` branch seçin; Main file path `app.py` olsun.
4. Deploy edin.

## Veri kalıcılığı hakkında kritik not
Varsayılan SQLite dosyası uygulamanın çalışma dizininde oluşur. Bulut platformlarında yerel dosyalar yeniden dağıtım/uyku/altyapı değişiminde kalıcı olmayabilir. Gerçek çiftlik verisi girmeden önce kalıcı disk veya yönetilen veritabanı, erişim kontrolü ve yedekleme kurulmalıdır.

## Hesaplama notları
- Basit kâr = kayıtlı net satış tutarı − kayıtlı üretim gideri. Bu, muhasebe/vergi kârı değildir; yatırımlar, finansman, destekler, stok değişimi ve eksik kayıtlar ayrıca değerlendirilmelidir.
- Toplam çalışma saati = kaydedilmiş işçilik saati + makine saati. Aynı zaman aralığı her ikisinde de kaydedilmişse toplamı iki kez sayabilir; bu yüzden özet bu tanımı açıkça belirtir.
- Sulama saati yalnızca bu sürümden itibaren girilen sulama sürelerinin toplamıdır; eski faaliyet kayıtlarında bu alan sıfır/boş olabilir.
- Yeni alanlar mevcut SQLite veritabanına şema yükseltmesiyle eklenir; mevcut kayıtlar silinmez. Eski işlemlerin ödeme şekli `Belirtilmedi` görünür, kullanıcı bunları doğrulamalıdır.
