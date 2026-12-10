# Global Trade Finder | v1.0
Türkçe, hibrit ticaret araştırma uygulaması. GitHub + Streamlit Community Cloud. GitHub Pages gerekmez.

## 1. GitHub kurulumu (Windows)
1. ZIP dosyasını sağ tıklayıp Tümünü Ayıkla. ZIP'i doğrudan yüklemeyin.
2. https://github.com/new adresinden `global-trade-finder` adında Private repository oluşturun. README eklemeyin.
3. Quick setup ekranında `uploading an existing file` bağlantısını açın. Ayıklanan klasörün İÇİNDEKİ dosya ve klasörleri yükleyin; app.py kökte olmalı. Gizli noktalı klasörleri de yükleyin. Commit changes seçin. Arayüz klasörleri kabul etmezse aşağıdaki Git yöntemini kullanın.
4. Actions sekmesinde Python tests iş akışı otomatik çalışır; yeşil onay bekleyin. Bu iş akışı uygulamayı barındırmaz.

### Alternatif: Git ile eksiksiz yükleme
Git for Windows: https://git-scm.com/download/win. Ayıklanan klasörde terminal açın. Kendi kullanıcı adınızı yazın:
```
git init -b main
git add .
git commit -m "Initial Global Trade Finder"
git remote add origin https://github.com/KULLANICI_ADI/global-trade-finder.git
git push -u origin main
```
Git kimlik bilgisi isterse kendi adınız ve e-postanızla git config user.name / user.email ayarlayın. GitHub oturum açma adımlarını tamamlayın.

## 2. Yayınlama
1. https://share.streamlit.io/ adresini açın, GitHub hesabınızı bağlayın.
2. Create app / Deploy a public app from GitHub veya mevcut repo dağıtma seçeneğini açın. Özel repo erişimi için GitHub yetkisini verin.
3. Repository: KULLANICI_ADI/global-trade-finder; Branch: main; Main file path: app.py.
4. Advanced settings varsa Python 3.12 seçin. Deploy. İlk aşamada API anahtarı gerekmez.
5. Uygulama ayarlarında erişimi Private olarak kontrol edin; lisanslı veriyi yalnızca yetkili kullanıcılara açın. Platform hesabınızda özel erişim mümkün değilse hassas veriyi yüklemeyin; yerelde çalıştırın.

## 3. İlk sorgu
GTİP 392490, Türkiye → Romanya, 2023–2025, Firma verisi yok, Sorgula. Comtrade erişilebilirse yıllık değer, net kg ve USD/kg gelir. Son yıllar henüz raporlanmamış olabilir. Ayna verisi ayrı gösterilir. Ülke seçimi ISO listesidir; Comtrade tüm bölgeleri veya kodları desteklemeyebilir. Kodlar HS6 düzeyine indirgenir; HS revizyonları arasında otomatik eşleştirme yapılmaz.

## 4. Firma kayıtları
Lisanslı kaynağınızın dışa aktardığı CSV/XLSX dosyasını examples/shipment_template.csv sütunlarına dönüştürüp uygulamaya yükleyin. Sütunlar İngilizce kalmalıdır. date ISO YYYY-MM-DD; hs metin (başındaki sıfırı koruyun); origin/destination ISO alpha-2; exporter/importer firma unvanı; source veri sağlayıcısı; record_id kaynak içinde benzersiz kayıt/satır kimliği. value_usd USD, net_kg kilogram; iletişim sütunları isteğe bağlı. FOB/CIF türü kaynakta ayrıca kontrol edilmeli; farklı değer temellerini karıştırmayın. Kaynaklar arası mükerrer kayıtlar otomatik belirlenmez. Aynı kaynak ve record_id tekrarı ilk satıra indirgenir. DEMO_ONLY.csv tamamen kurgusaldır; yalnızca test için yükleyin, gerçek ticaret analizi yapmayın.

## 5. Ücretli API
Market Inside, Panjiva veya ImportGenius gibi sağlayıcılardan ülke çifti/HS6 kapsamı, API erişimi, kullanım ve dışa aktarma lisansı isteyin. Türkiye-Romanya firma isimleri garanti değildir. Bu sürüm sağlayıcıya özel hazır bağlantı içermez. trade.py içindeki licensed_api fonksiyonu aşağıdaki kendi normalleştirilmiş HTTPS adaptör sözleşmesini kullanır:
GET URL?hs=392490&origin=TR&destination=RO&start_date=2023-01-01&end_date=2025-12-31
Authorization: Bearer TOKEN
Yanıt: {"records": [{"date":"2025-01-01","hs":"392490","origin":"TR","destination":"RO","exporter":"...","importer":"...","source":"...","record_id":"..."}]}
Sağlayıcı sözleşmesine göre parametre, kimlik doğrulama, alan dönüşümü ve sayfalama uygulanmalıdır. Tüm sayfalar adaptörde tamamlanmalıdır. Streamlit App settings > Secrets alanına .streamlit/secrets.example.toml içeriğini gerçek adaptör URL ve token ile girin. GitHub'a token yüklemeyin. Yerelde aynı ayarlar .streamlit/secrets.toml dosyasına yazılır. Firma kayıtları sunucuda kalıcı saklanmaz; oturumda tutulur.

## 6. İletişim, rakip analizi, Excel
İletişim alanları kaynakta varsa listelenir; eksikse araştırma linki ile manuel kontrol gerekir. Otomatik web/e-posta keşfi veya doğrulaması yoktur. Rakip ve müşteri analizi kayıtlı ilişkileri gruplar, şirket isimlerini tam eşleşmeyle ele alır. Excel sorgu, uyarılar, firma kayıtları, ilişkiler, iletişim ve mevcut pazar tablolarını içerir. Fiyat göstergesi USD/kg birim değeridir.

## 7. Yerel çalışma
Python 3.12 kurun, klasörde terminal açın:
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```
Tarayıcı: http://localhost:8501. Test: `.venv\Scripts\python -m unittest discover -s tests -v`.

## 8. Sorun giderme
429: API limitini bekleyip yeniden deneyin. Boş veri: başka yıl veya ayna veri deneyin; sıfır ticaret değildir. Firma listesi boş: kaynak bağlantısı veya dosya ve filtreleri kontrol edin. Kod başındaki sıfır Excel'de kaybolmuşsa metin olarak yeniden aktarın. API anahtarı yanlışsa sağlayıcı ayarlarını kontrol edin. 5 yıldan geniş sorgu desteklenmez.

## Kaynaklar
https://comtrade.un.org/en/api-docs
https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
https://api-docs.marketinsidedata.com/

## Test durumu
Dört birim testi ve Python sözdizimi kontrolü geçti. Comtrade testi taklit HTTP yanıtı ile yapıldı; canlı ağ, Streamlit dağıtımı ve ücretli servis entegrasyonu doğrulanmadı. Üretim öncesi lisans, gizlilik, erişim ve kapsam kontrolü gerekir.
