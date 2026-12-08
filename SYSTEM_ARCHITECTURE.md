
# SMARTFLOW AI
## Sistem Mimarisi ve Teknik Tasarım

### 1. Genel Mimari
SmartFlow AI, modüler bir akıllı trafik yönetim sistemidir. Python, C++ ve MIPS Assembly bileşenlerinden oluşur.

### 2. AI Engine – Python
- Trafik verilerinin analizi
- Random Forest ile trafik riski tahmini
- Anomali tespiti
- Trafik senaryolarının simülasyonu
- Akıllı karar mekanizması

### 3. Route Engine – C++ ve Python
- Graf tabanlı yol ağı modelleme
- Komşuluk listesi ile veri saklama
- Dijkstra algoritması
- Alternatif rota hesaplama
- Trafik riskine göre sıralama
- Öncelik kuyruğu kullanımı

### 4. Processor – MIPS Assembly
- Araç sayısının alınması
- Ortalama hızın alınması
- Aritmetik risk hesaplama
- Karşılaştırma ve koşullu dallanma
- Trafik seviyesinin belirlenmesi

### 5. Veri Akışı
1. Trafik verileri sisteme alınır.
2. AI modeli trafik riskini tahmin eder.
3. Rota motoru yol maliyetlerini değerlendirir.
4. En uygun ve alternatif rotalar hesaplanır.
5. Sonuçlar kullanıcıya terminal üzerinden gösterilir.

### 6. Kullanılan Teknolojiler
- Python
- C++
- MIPS Assembly
- NumPy
- Scikit-learn
- VS Code
- MARS MIPS Simulator

### 7. Gelecek Geliştirmeler
- Gerçek zamanlı trafik verisi
- Daha büyük ve çeşitli eğitim veri setleri
- Donanım üzerinde gerçek zamanlı uygulama
- Gelişmiş rota optimizasyonu
