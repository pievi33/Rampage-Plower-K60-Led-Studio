# Rampage HID LED Protocol Analysis & Visualizer (PoC)

Bu proje, donanım aydınlatma seçenekleri kısıtlı olan Rampage Plower K60 mekanik klavyenin HID haberleşmesini inceleyerek geliştirdiğim kişisel bir **Proof of Concept (Kavram Kanıtlama)** ve özel LED kontrol çalışmasıdır.

> ⚠️ **Donanım & Uyumluluk Notu:** Bu çalışma genel bir son kullanıcı yazılımı değildir. `VID: 0x1A2C`, `PID: 0x6B5A` ve `0xFF01` (Vendor-defined HID Usage Page) parametreleri baz alınarak geliştirilmiştir. Farklı donanım revizyonlarında veya başka klavyelerde rapor yapıları farklı olabileceği için her sistemde doğrudan çalışmayabilir.

---

## 🎛️ Özelliklerin Çalışma Mantığı

* **Tepkisel Tuş (Reactive Key):** `pynput` klavye dinleyicisi üzerinden seçilen tuşlara (örneğin `WASD` ve `SPACE` veya %60 düzendeki diğer tuşlar) basıldığında klavye ışığında anlık flaş tetikler. Flaş süresi kaydırıcı ile milisaniye/saniye bazında ayarlanabilir; hiçbir tuş girdisi kaydedilmez veya loglanmaz.
* **Net Bass / Vokal / Tiz Modları:** Windows WASAPI (`pycaw`) üzerinden okunan ses tepe değeri ve anlık değişim hızı (delta) işlenerek farklı karakterlerde tepki üretilir:
  * **Net Bass:** Ani ses sıçramalarını ve sert vuruşları hızlı yakalayıp vuruş bittiğinde kademeli sönümlenen tepki üretir.
  * **Vokal:** Orta yoğunluktaki ses zarfını daha dengeli ve akıcı şekilde takip eder.
  * **Net Tiz:** Ses seviyesindeki hızlı kıpırtıları ve keskin değişimleri öne çıkarır.
  * **Uygulama Filtresi:** İsteğe bağlı olarak tüm sistem sesi yerine yalnızca hedeflenen uygulama oturumunu (örneğin `spotify.exe`) dinleyerek diğer uygulamaların seslerini dışarıda bırakır.
* **32 Adımlı Ritim Oluşturma:** 32 adımlık sıralı matris üzerinden istenen adımlar aktif/pasif olarak işaretlenir, özel bir isimle kaydedilir ve dinamik efekt listesine eklenerek hız çarpanıyla döngüsel olarak oynatılır.

---

## 📂 Proje Yapısı

* `rampage_led_studio_v4.py` — HID (`0xFF01`) paket gönderimi, WASAPI ses analizi, tepkisel tuş/ritim mantığı ve arayüz kodunu içeren ana dosya *(profil ve özel desen kayıtları çalıştırıldığında yerel JSON dosyalarına yazılır)*.

---

## 🖼️ Ekran Görüntüleri

> Aşağıdaki görsel adlarını repoya yüklediğin ekran görüntülerinin dosya adlarıyla (örneğin `arayuz.png`, `muzik-ritim.png`, `tus-secici.png`) eşleştirmen yeterlidir.

### Arayüz Görünümü
![Arayüz Görünümü](<img width="1151" height="742" alt="image" src="https://github.com/user-attachments/assets/a9bc9d43-1f70-47a4-93a2-4d4491f9d1f3" />
)

### Müzik Senkronu, Tepkisel Tuş & Ritim Tasarımcısı
![Müzik ve Ritim Ayarları](<img width="1148" height="762" alt="image" src="https://github.com/user-attachments/assets/32363912-e969-4922-8599-6c85910410d6" />

![Tuş Seçici ve Ritim Matrisi](<img width="1151" height="749" alt="image" src="https://github.com/user-attachments/assets/0028d120-7b6a-4e08-ade5-83667ad40044" />
<img width="1141" height="742" alt="image" src="https://github.com/user-attachments/assets/9cc27178-0dba-4700-a6b8-dcca532d60d9" />
)

---


*Geliştirici: Pievi*
