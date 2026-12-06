# Rampage LED Studio

Rampage mekanik klavyeler için HID tabanlı, müzik ve ses dalgasıyla anlık senkronize çalışan açık kaynaklı LED kontrol stüdyosu.

Dahili aydınlatma modları sınırlı olan klavyelere masaüstü üzerinden gelişmiş dinamik efektler ve düşük gecikmeli ses senkronizasyonu kazandırmak amacıyla Python ile geliştirilmiştir.

---

## ⚡ Özellikler

* **Anlık Müzik & Ritim Senkronu:** WASAPI arayüzü ile sistem sesini mikrosaniye düzeyinde analiz eder; anlık vuruşlarda (kick/bass), vokallerde veya tizlerde ışık şiddetini ve ritmini kontrol eder.
* **Uygulama Filtresi (App Isolation):** Yalnızca seçilen uygulamanın (örn. `spotify.exe`) sesini dinler; arka plandaki oyun veya tarayıcı seslerini filtreler.
* **18+ Dinamik Efekt:** Sinematik Nefes (Soft-PWM), Kuzey Işıkları, Mum Işığı, Neon Pulse, Süpernova, Matrix Yağmuru ve F1 Start Işıkları gibi akıcı geçiş modları.
* **Tepkisel Tuş Haritası:** Belirlenen tuş kombinasyonlarına (WASD, Space, vb.) basıldığında anlık flaş ve geri sönümleme tepkisi.
* **Global Kısayollar:** Oyun veya tam ekran uygulamalardan çıkmadan klavye modunu (`Ctrl + Alt + 1/2/3/4/0`) ve parlaklığı değiştirme.
* **Mors Alfabesi Yazdırıcı:** Girilen metinleri klavye ışığıyla Mors koduna dönüştürerek oynatma.
* **Profil Yönetimi & Uyku Modu:** Farklı ortamlar için ayar profilleri kaydetme ve hareketsizlik süresinde otomatik uykuya geçme.
* **Sistem Tepsisi (Tray):** Arka planda kaynak tüketmeden çalışabilme ve tek tıkla mod geçişi.

---

## 🛡️ Güvenlik ve Donanım Notu

* **Tuş Dinleme (pynput):** Kod içerisindeki klavye dinleyicisi yalnızca *Tepkisel Tuş* modunda seçili tuşlara basıldığında flaş patlatmak, hareketsizlik süresinde uyku moduna geçmek ve *Ctrl+Alt* kısayollarını yakalamak için kullanılır. **Hiçbir tuş kaydı veya loglama yapılmaz.**
* **HID İletişimi:** Klavye üzerindeki entegreye voltaj/donanım zorlaması yapılmaz; cihazın standart `0xFF01` kontrol raporları kullanılır.

---

## 🚀 Kurulum & Çalıştırma

Gerekli kütüphaneleri yükleyin:

```bash
pip install hidapi customtkinter pillow pycaw pynput pystray
