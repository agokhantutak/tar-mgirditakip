# 2026 Excel — ilk denetim bulguları

Kaynak dosya: `TARLA GENEL - 2026 yz.xlsx` (9 sayfa: Sayfa1 ve 8 ürün/tarla sayfası).

1. **Genel özet formülü:** `Sayfa1!G13 = SUM(G5:G10)`; 7. tarla olan Bağlar çerezlik satır 11 toplam dışında kalıyor. `Sayfa1!H14 = SUM(D5:D12)` ve `Sayfa1!I14 = SUM(H5:H10)` gibi aralıklar aynı kapsamı kullanmıyor.
2. **Çakıllık kabak maliyeti:** genel özet varsayımı `11 × 41.900 = 460.900 TL`; ürün sayfasında görünen toplam 457.180 TL; fark 3.720 TL.
3. **Çakıllık mısır maliyeti:** genel özet varsayımı `13 × 29.000 = 377.000 TL`; ürün sayfasında görünen toplam 372.300 TL; fark 4.700 TL.
4. **Çakıllık kabak fiyatı:** özet 151,30 TL/kg, ürün sayfası 155 TL/kg; 3.300 kg için fiyat farkı 12.210 TL hasılat farkı yaratır.
5. **Çakıllık mısır fiyatı:** özet 15,50 TL/kg, ürün sayfası 15 TL/kg; 60.000 kg için 30.000 TL hasılat farkı yaratır.
6. **Ödeme sütunları:** EVET/HAYIR, boş hücre ve sayısal tutarlar aynı alanda kullanılıyor; güvenilir ödeme bakiyesi hesaplamak için ayrı ödeme hareketleri gerekir.
7. **Sıfır ve boşlar:** sıfır fiyat/miktar, sabit yazılmış tutarlar ve eksik hücreler aynı anlamda değil. Belge kontrolü olmadan eksik kayıt varsayımı yapılmamalı.
8. **Yatırım/işletme gideri:** taş kırma, sulama sistemi/parçası gibi varlık veya arazi iyileştirme kalemleri bazı ürün sayfalarında normal sezon gideriyle aynı toplamda yer alıyor.
9. **Alan birimi:** yeni uygulama 1 dönüm = 2.500 m² özel kabulini kullanır. Resmî kayıtlarla karşılaştırmada birim doğrulanmalı.

Bu rapor ilk risk listesidir; tüm hücrelerin ve her giderin faturayla mutabakatı değildir. Excel dosyası otomatik düzeltilmemiştir.
