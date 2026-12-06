# Rampage HID LED Protocol Analysis & Visualizer (PoC)

Bu proje, standart aydınlatma modları kısıtlı olan Rampage mekanik klavyenin donanım haberleşmesini inceleyerek geliştirilmiş bir **Proof of Concept (Kavram Kanıtlama)** ve özel LED kontrol çalışmasıdır.

> ⚠️ **Donanım & Uyumluluk Notu:** Bu araç genel bir son kullanıcı yazılımı değildir. `VID: 0x1A2C`, `PID: 0x6B5A` ve `0xFF01` (Vendor-defined HID Usage Page) parametreleri temel alınarak geliştirilmiştir. Farklı donanım revizyonlarında, anakart/USB kontrolcülerinde veya başka modellerde rapor tanımlayıcıları (Report ID) farklılık gösterebileceği için her sistemde doğrudan çalışmayabilir.

---

## 🛠️ Teknik Yaklaşım & Nasıl Çalışır?

* **HID Feature Report Enjeksiyonu:** Klavye donanımına Windows HID API (`hidapi`) üzerinden standart `0xFF01` veri kanalı kullanılarak ham aydınlatma kontrol paketleri (`[7, 1, 4, 4, 255...]` / `[7, 0, 0, 0...]`) gönderilir.
* **Sinyal & Ritim Ayrıştırma:** Windows WASAPI (`pycaw`) ile ses çıkışı analiz edilir; transient (ani vuruş) ve zarf takip algoritmalarıyla düşük gecikmeli tepki üretilir.
* **Süreç İzolasyonu:** İsteğe bağlı olarak genel sistem sesi yerine yalnızca hedeflenen ses oturumu (örn: `spotify.exe`) taranarak arka plan parazitleri filtrelenir.
* **Girdi Entegrasyonu:** `pynput` kütüphanesi; donanıma basılan seçili tuşlarda (WASD/Space vb.) tepkisel ışık patlatmak, hareketsizlik süresinde donanımı uykuya almak ve global makro kısayolları (`Ctrl + Alt`) yakalamak amacıyla yerel olarak kullanılmıştır (herhangi bir loglama/veri kaydı yapılmaz).

---

## 📂 Proje Yapısı

* `rampage_led_studio_v4.py` — HID haberleşmesi (`0xFF01`), WASAPI ses analizi ve arayüz mantığını içeren kaynak kod. *(Çalıştırıldığında özel desenler ve profiller için yerel JSON dosyaları otomatik oluşturulur.)*

---

<img width="1148" height="762" alt="image" src="https://github.com/user-attachments/assets/32363912-e969-4922-8599-6c85910410d6" />


*Geliştirici: Pievi*
