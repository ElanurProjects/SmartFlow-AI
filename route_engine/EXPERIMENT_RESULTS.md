
# SMARTFLOW AI
## Dinamik Trafik ve Rota Optimizasyonu - Deney Raporu

### 1. Deneyin Amacı

Bu deneylerin amacı, AI destekli rota optimizasyon sisteminin farklı trafik yoğunluğu koşullarında nasıl karar verdiğini incelemektir.

Sistem, Python ile üretilen yol bazlı trafik tahminlerini C++ Dijkstra algoritmasında kullanmaktadır.

### 2. Deney Ortamı

- Programlama dili: C++
- Yapay zekâ: Python Random Forest Regressor
- Rota algoritması: Dijkstra
- Veri yapısı: Graf ve komşuluk listesi
- Kavşak sayısı: 5
- Yol sayısı: 7
- Başlangıç: A
- Hedef: E

### 3. Deney 1 - Normal Trafik

Normal trafik tahminleri kullanılarak üç rota yaklaşımı karşılaştırılmıştır.

| Yöntem | Rota | Maliyet |
|---|---|---:|
| Sadece mesafe | A-C-E | 14.00 |
| Sabit trafik riski | A-B-D-E | 61.34 |
| AI destekli | A-B-D-E | 134.47 |

Sonuç: Trafik riskini dikkate alan yöntemler, yalnızca mesafeye göre karar veren yöntemden farklı rota seçmiştir.

Not: Maliyet fonksiyonları farklı olduğundan maliyet değerleri doğrudan performans puanı olarak karşılaştırılmamalıdır.

### 4. Deney 2 - Tek Yol Yoğunluğu

R4 yolunun tahmini trafik yoğunluğu 100/100 seviyesine çıkarılmıştır.

| Durum | Rota | Maliyet |
|---|---|---:|
| Normal | A-B-D-E | 134.47 |
| R4 yoğun | A-C-E | 162.58 |

Sonuç: R4 yolundaki yoğunluk artışı sonrasında sistem alternatif rotaya geçmiştir.

### 5. Deney 3 - Çoklu Yol Yoğunluğu

R4 ve R6 yollarının tahmini yoğunluğu aynı anda 100/100 seviyesine çıkarılmıştır.

| Durum | Rota | Maliyet |
|---|---|---:|
| Normal | A-B-D-E | 134.47 |
| R4 ve R6 yoğun | A-B-D-E | 170.99 |

Sonuç: Trafik yoğunluğu artmasına rağmen mevcut rota en düşük maliyetli seçenek olarak kalmıştır.

### 6. Genel Değerlendirme

Üç deney sonucunda sistemin trafik koşullarındaki değişimlere göre rota maliyetlerini yeniden hesapladığı gözlemlenmiştir.

Tek yol yoğunluğu senaryosunda rota değişmiş, çoklu yoğunluk senaryosunda ise mevcut rota korunmuştur.

Bu sonuçlar, sistemin maliyet tabanlı karar mekanizmasının kontrollü simülasyon ortamındaki davranışını göstermektedir.

### 7. Veri Sınırlılıkları

Deneylerde kullanılan trafik verileri sentetiktir. Sonuçlar gerçek şehir trafiğinde doğrulanmış performans olarak değerlendirilmemelidir.

Gerçek trafik verileriyle daha kapsamlı eğitim ve test yapılması gerekmektedir.

### 8. Sonuç

SmartFlow AI, yol bazlı trafik tahminlerini C++ rota optimizasyon motoruna aktarabilmekte ve farklı trafik senaryolarında rota kararlarını yeniden hesaplayabilmektedir.
