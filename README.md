# Music Visualizer — PC Masaüstü & Telefon

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![PyWebView](https://img.shields.io/badge/PyWebView-Masa%C3%BCst%C3%BC-0d0d0f?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-PC%20%E2%86%94%20Telefon%20Senk-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![PWA](https://img.shields.io/badge/Mobil-PWA%20%2B%20QR-e4c68e?style=for-the-badge)

PC'de **terminal açmadan kendi yerel masaüstü penceresinde** çalışan, aynı anda arka plandaki **FastAPI** sunucusu sayesinde aynı Wi-Fi ağındaki telefonlardan da **QR kod** ile bağlanılabilen yerel müzik çalar, gerçek zamanlı ritim görselleştirici ve senkronize şarkı sözü uygulaması.

<p align="center">
  <img src="docs/screenshots/01-home-search.png" alt="Music Visualizer Ana Ekran ve Canlı Arama" width="100%" />
</p>

---

## Öne Çıkan Özellikler

- **Masaüstü Uygulaması (Terminal Penceresi Yok):** `pywebview` (Edge WebView2) ile PC'de tarayıcı açmadan Spotify benzeri kendi yerel penceresinde çalışır; `F` tuşuyla Windows üst çubuğu tamamen gizlenen gerçek çerçevesiz tam ekrana geçer.
- **Kapsamlı Şarkı Arama & Tam Sürüm Dinleme:** FastAPI backend'i üzerinden **YouTube (`yt-dlp`)** araması ile Türkçe ve yabancı neredeyse tüm şarkıları tam sürüm çalar; otomatik **Audius** yedeği ve Range/CORS ses proxy'si ile hem PC'de hem telefonda (Android & iPhone Safari) ileri/geri sarma ve EQ animasyonu sorunsuz çalışır.
- **Şarkıyı Sözleriyle (`.lrc`) Birlikte İndirme:** Her şarkı satırından veya oynatıcı içinden tek tıkla ses + senkronize `.lrc` söz dosyasını birlikte indirebilirsiniz. PC masaüstünde doğrudan `Müzik\MusicVisualizer` klasörüne kaydedip klasörü açar; telefonda/tarayıcıda `.zip` paketi indirir. Yerel dosya yüklerken aynı adlı `.lrc` dosyaları otomatik eşleşir.
- **PC & Telefon Ortak Kütüphane (SQLite):** Beğenilen şarkılar, çalma listeleri, seçili tema ve mod tercihleri yerel SQLite veritabanında tutulur; PC ve telefon arasında otomatik senkronize olur.
- **Tek Tıkla Mobil Bağlantı (QR Kod + PWA):** Sağ üstteki **Telefon** butonundan çıkan çevrimdışı SVG QR kodu kamerayla okutup telefonda anında açabilir, *"Ana ekrana ekle"* ile mobil uygulama gibi kullanabilirsiniz.
- **Gerçek Zamanlı Ses Görselleştirme:** Web Audio API ile 48 bantlı EQ spektrumu, bas tepkili dinamik arka plan gradyanı ve kapak nabız animasyonu.
- **Senkronize Şarkı Sözleri (LRCLIB Proxy):** Yerleşik `/api/lrclib/...` proxy'si ile CORS engeline takılmadan otomatik `.lrc` söz çeker; `-0.5s / +0.5s` ince senkron ayarı, elle söz arama ve `.lrc` yapıştırma/yükleme sunar.
- **Sinema Modu & Göz Dostu Sakin Mod:** Fare ~3.2 saniye hareketsiz kalınca tüm kontroller ve imleç kaybolur, ekranda yalnızca sözler kalır. `Sakin Mod` (`C`) ile EQ ve yanıp sönen bas animasyonları tamamen kapatılabilir.

---

## Ekran Görüntüleri — Modlar ve Görünümler

### 1. Görünüm Düzenleri & Söz Animasyon Stilleri

Uygulama içinde oynatıcı üst barından anlık olarak **3 farklı düzen** (`Bölünmüş`, `Odak`, `Kapak`) ve **2 farklı söz stili** (`Kinetik`, `Kayan`) arasında geçiş yapabilirsiniz:

| Bölünmüş Düzen + Kinetik Sözler *(Krem & Altın)* | Odak Düzeni + Kinetik Sözler *(Zümrüt & Gece)* |
| :---: | :---: |
| ![Bölünmüş Düzen ve Krem Altın Teması](docs/screenshots/03-visualizer-split-gold.png) | ![Odak Düzeni ve Zümrüt Gece Teması](docs/screenshots/04-visualizer-focus-emerald.png) |
| Albüm kapağı, senkron ayarı (`-0.5s / +0.5s`), kinetik sözler ve 48 bant EQ bir arada. | Kapak gizlenir; tüm ekran merkezde büyük, yüksek kontrastlı sözlere ayrılır. |

| Kayan Sözler Stili *(Ametist & Neon)* | Kapak Düzeni *(Saf Monokrom)* |
| :---: | :---: |
| ![Kayan Sözler ve Ametist Neon Teması](docs/screenshots/05-visualizer-scroll-amethyst.png) | ![Kapak Düzeni ve Saf Monokrom Teması](docs/screenshots/08-visualizer-cover-mono.png) |
| Tüm şarkı sözleri otomatik kayar; herhangi bir satıra dokunarak şarkıda o ana sarabilirsiniz. | Büyük albüm kapağı ve ritme duyarlı nabız animasyonu ön plandadır. |

---

### 2. Göz Dostu Sakin Mod & Sinema Modu (Otomatik Gizleme)

Uzun dinlemelerde göz yorgunluğunu önlemek ve dikkati yalnızca müziğe/sözlere odaklamak için iki özel mod bulunur:

| Göz Dostu Sakin Mod *(Kızıl & Siyah — `C`)* | Sinema Modu / Otomatik Gizleme *(Kapak Uyumu)* |
| :---: | :---: |
| ![Sakin Mod — Ritim Animasyonsuz](docs/screenshots/06-visualizer-calm-crimson.png) | ![Sinema Modu — Fare Sabitken Kontroller Gizli](docs/screenshots/07-visualizer-cinema-idle.png) |
| Sözlerin altındaki EQ çubukları, arka plan ışık dalgalanmaları ve kapak nabız zıplaması kapanır; sabit ve yumuşak bir gradyan kalır. | Fare **~3.2 saniye** hareket etmediğinde tüm üst/alt butonlar ve fare imleci yumuşakça kaybolur; fareyi oynatınca geri gelir. |

---

### 3. Telefondan QR Bağlantısı & Mobil Arayüz (PWA)

Bilgisayar ve telefon aynı Wi-Fi ağındayken ekstra uygulama kurmadan telefondan tam ekran görselleştirici ve kütüphane deneyimi sunar:

| Tek Tıkla QR Kod Bağlantısı (PC) | Mobil Arayüz (Android & iPhone) |
| :---: | :---: |
| <img src="docs/screenshots/02-phone-qr.png" alt="Telefondan QR ile Bağlanma Modalı" width="540" /> | <img src="docs/screenshots/09-mobile-view.png" alt="Mobil Uygulama Görünümü" width="230" /> |
| Sağ üstteki **Telefon** butonu çevrimdışı SVG QR kodu ve kopyalanabilir LAN adresini gösterir. | Alt gezinme barı, dokunmatik oynatıcı ve *Ana Ekrana Ekle (PWA)* desteği. |

---

## 6 Farklı Tema Sistemi

Tema değiştirme düğmesi (veya **`T`** kısayolu / sol menüdeki renk noktaları) ile anlık geçiş yapabilirsiniz; tercihiniz SQLite veritabanına kaydedilerek PC ve telefon arasında senkronize edilir:

| Tema | Renk Paleti | Özellik |
| :--- | :--- | :--- |
| **Kapak Uyumu** | Dinamik (Albüm Kapağından) | Çalan şarkının albüm kapağından baskın renkleri Canvas ile otomatik analiz edip arka planı ve vurgu rengini uyarlar. |
| **Krem & Altın** | `#e4c68e` / `#0d0d0f` | Sıcak altın vurgular ve koyu stüdyo arka planı. |
| **Zümrüt & Gece** | `#6ee1af` / `#0a1210` | Derin gece yeşili ve yumuşak zümrüt parlamaları. |
| **Ametist & Neon** | `#c896fa` / `#0f0b16` | Mor/lavanta neon vurgular, gece dinlemeleri için ideal. |
| **Kızıl & Siyah** | `#f57373` / `#100b0c` | Yüksek kontrastlı koyu kırmızı atmosfer. |
| **Saf Monokrom** | `#eeeef2` / `#0a0a0c` | Minimalist siyah-beyaz tasarım. |

---

## Kurulum ve Çalıştırma (Windows)

Gereksinim: **Windows 10/11** ve **Python 3.10+** *(kurulu değilse kurulum sihirbazı `winget` ile otomatik kurmayı teklif eder)*.

### 1. İlk Kurulum (Tek Seferlik)
Projeyi GitHub'dan indirdikten sonra **`desktop/setup.bat`** dosyasına çift tıklayın. Otomatik kurulum sihirbazı sırayla:
1. Bilgisayarınızdaki Python 3'ü bulur (`PATH`'e eklenmemiş olsa bile standart klasörlerde arar; yoksa `winget` ile kurulum önerir),
2. `.venv` sanal ortamını oluşturup `requirements.txt` bağımlılıklarını kurar,
3. **Windows Masaüstünüze `Music Visualizer` kısayolu** oluşturur,
4. Onayınızla uygulamayı hemen başlatır.

### 2. Terminal Açmadan Başlatma
- **Masaüstü Kısayolu / Çift Tıkla:** Masaüstündeki **`Music Visualizer`** kısayoluna veya `desktop/MusicVisualizer.vbs` dosyasına çift tıklayın — siyah terminal penceresi hiç açılmadan doğrudan masaüstü uygulaması açılır.
- **VS Code İçinden:** Klasörü VS Code'da açıp **`F5`** tuşuna basın (*Run and Debug → Music Visualizer (Masaüstü Uygulaması)*).

### 3. Telefonda Açma (Android & iPhone)
1. Telefonunuzun bilgisayarınızla **aynı Wi-Fi ağına** bağlı olduğundan emin olun.
2. PC uygulamasında sağ üstteki **Telefon** butonuna tıklayın ve çıkan **QR kodu** telefonunuzun kamerasıyla okutun.
3. İlk açılışta Windows Güvenlik Duvarı izin isterse **Özel ağlar (Private networks)** seçeneğini onaylayın.
4. Tarayıcı menüsünden **Ana ekrana ekle** diyerek uygulama simgesi olarak kurabilirsiniz.

Ayrıntılı kurulum notları için bkz: [`docs/KURULUM.md`](docs/KURULUM.md)

---

## Klavye Kısayolları (PC)

| Tuş | İşlev |
| :---: | :--- |
| `Space` | Oynat / Duraklat |
| `←` / `→` | 5 saniye geri / ileri sar |
| `T` | Tema değiştir (6 tema arasında döner) |
| `L` | Söz animasyon stilini değiştir (`Kinetik` / `Kayan`) |
| `E` | EQ ritim spektrumunu aç / kapat |
| `C` | **Sakin Mod** (göz dostu, ritim animasyonsuz) aç / kapat |
| `F` | Gerçek çerçevesiz tam ekran aç / kapat |
| `Esc` | Açık pencereyi / tam ekranı kapat veya kütüphaneye dön |

---

## Backend API Uç Noktaları (FastAPI)

| Metod & Yol | Açıklama |
| :--- | :--- |
| `GET /api/health` | Sunucu durumu ve aktif port bilgisi |
| `GET /api/search?q=...&source=auto` | YouTube (`yt-dlp`) birincil + Audius yedek şarkı araması |
| `GET /api/stream/yt/{video_id}` | `Range` (ileri/geri sarma) ve CORS destekli `audio/mp4` ses akışı |
| `POST /api/download/save-local` | PC'de ses + `.lrc` dosyasını doğrudan `Müzik\MusicVisualizer` klasörüne kaydeder |
| `POST /api/download/bundle` | Mobil/tarayıcı için ses + `.lrc` dosyasını `.zip` paketi olarak indirir |
| `GET` / `PUT /api/store` | SQLite ortak kütüphane (çalma listeleri, beğenilenler, tema ve modlar) |
| `GET /api/lrclib/{path}` | LRCLIB senkronize şarkı sözü proxy'si |
| `GET /api/cover?url=...` | Albüm kapağı CORS proxy'si (*Kapak Uyumu* renk analizi için) |
| `GET /api/network-info` | Yerel Wi-Fi IP adresi ve çevrimdışı SVG QR kodu |

---

## Proje Yapısı

```text
MusicVisualizer/
├── backend/
│   ├── __init__.py
│   ├── app.py                  # FastAPI ana sunucu giriş noktası
│   ├── database.py             # SQLite ortak kütüphane (PC & Telefon senkronizasyonu)
│   ├── music_service.py        # YouTube (yt-dlp) & Audius arama, akış ve indirme servisi
│   └── routes.py               # FastAPI API uçları (/api/search, /api/stream, /api/download, /api/store)
├── desktop/
│   ├── launcher.py             # PyWebView masaüstü penceresi, çerçevesiz tam ekran köprüsü + FastAPI
│   ├── MusicVisualizer.vbs     # Terminal penceresiz Windows başlatıcısı
│   └── setup.bat               # Akıllı Windows kurulum sihirbazı (.venv + masaüstü kısayolu)
├── docs/
│   ├── KURULUM.md              # Ayrıntılı kurulum ve kullanım kılavuzu
│   └── screenshots/            # Uygulamanın tüm mod ve temalarına ait ekran görüntüleri
├── frontend/
│   ├── index.html              # PC ve mobil uyumlu uygulama arayüzü (Web Audio API + Canvas)
│   └── manifest.json           # Mobil PWA (Ana ekrana ekle) yapılandırması
├── .gitignore                  # GitHub'a gönderilmeyecek yerel dosyalar (.venv, data/, .appdata/)
├── README.md                   # Proje ana dokümantasyonu
└── requirements.txt            # Python bağımlılıkları
```
