# Music Visualizer — Kurulum ve Kullanım Kılavuzu

Artık terminal açmanıza gerek yok! Uygulama PC'de **kendi yerel penceresinde** çalışır ve aynı anda arka planda **FastAPI** sunucusuyla aynı Wi-Fi ağındaki telefonlara hizmet verir.

## 1. İlk Kurulum (Tek Seferlik)

1. `desktop/setup.bat` dosyasına çift tıklayın.  
   Kurulum sihirbazı Python 3'ü otomatik bulur (kurulu değilse `winget` ile kurmayı teklif eder), `.venv` sanal ortamını oluşturup tüm kütüphaneleri kurar, **Masaüstünüze `Music Visualizer` kısayolu** ekler ve uygulamayı başlatır.

## 2. Terminal Olmadan Başlatma

- **Windows Klasörden / Masaüstünden Çift Tık:**  
  `desktop/MusicVisualizer.vbs` dosyasına çift tıklayın. Siyah terminal penceresi açılmadan doğrudan **Music Visualizer** masaüstü penceresi açılır.  
  *(İsterseniz bu dosyaya sağ tıklayıp **Kısayol Oluştur** diyerek kısayolu Masaüstüne taşıyabilirsiniz.)*
- **VS Code İçinden Tek Tık:**  
  VS Code'da **`F5`** tuşuna basın (*Run and Debug → Music Visualizer (Masaüstü Uygulaması)*).

## 3. Telefonda Kullanma (Android & iPhone)

1. PC'de Music Visualizer açıkken sağ üstteki **Telefon** butonuna tıklayın.
2. Ekranda çıkan **QR kodu** telefonunuzun kamerasıyla okutun (veya altındaki `http://192.168.x.x:8000` adresini telefon tarayıcısında açın).
3. Telefon ve bilgisayar **aynı Wi-Fi ağında** olmalıdır.
4. *(İlk açılışta Windows Güvenlik Duvarı sorarsa **"Özel ağlar (Private networks)"** için izin verin.)*
5. **Telefona uygulama gibi kurmak için:**
   - **Android (Chrome):** Sağ üst üç nokta → **Ana ekrana ekle**.
   - **iPhone (Safari):** Paylaş simgesi → **Ana Ekrana Ekle**.
