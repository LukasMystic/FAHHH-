# Panduan uji ESP-NOW SIC8 F5

Tujuan tes pertama adalah lihat satu paket dummy per detik dari **ESP32-CAM** ke **ESP32 tongkat**, lalu cek apa yang terjadi saat kamera dimatikan dan dinyalakan kembali. Hasil tes ini dipakai untuk memutuskan kapan tim bisa lanjut ke output model F5 yang asli.

## 1. Yang William lakukan sekarang

1. Kirim **satu ZIP utuh** ke teman yang pegang kedua board. Di dalamnya ada `f5_receiver`, `f5_dummy_sender`, dan library `SentraF5Bench` yang dipakai keduanya.
2. Minta dia siapkan **ESP32 tongkat**, **ESP32-CAM dengan MB programmer**, kabel **USB data**, dan laptop dengan **Arduino IDE**. Saat menguji, kedua board perlu tetap menyala bersamaan.
3. Minta teman upload **receiver dulu** dan kirim satu baris Serial Monitor yang diawali `F5 RECEIVER STA_MAC=`. Setelah dapat alamatnya, William bisa isi alamat di sketch sender dari Mac lalu kirim balik file sender. Teman juga bisa langsung mengisinya sendiri saat bench.
4. Siapkan tempat untuk menyimpan log receiver dari tiga kondisi. Ambil log saat paket masuk, saat kamera mati, dan saat kamera menyala kembali.

Pesan yang bisa dikirim bersama ZIP

> Guys, aku udah siapin dua sketch buat tes sambungan ESP32-CAM ke ESP32 tongkat. Yang pegang board, boleh extract ZIP ini terus ikutin panduannya? Upload receiver ke ESP32 tongkat dulu, terus kirim baris `F5 RECEIVER STA_MAC=...` dari Serial Monitor. Dari situ aku bisa isi alamatnya di sketch kamera. Nanti pas tes kita cek paketnya masuk dan link-nya pulih setelah kamera dimatiin lalu dinyalain lagi.

## 2. Setup laptop yang dipakai upload

1. Extract ZIP. Buka Arduino IDE. Kalau paket **esp32 by Espressif Systems** sudah terpasang, lanjut ke langkah 3 dan catat versinya dari Boards Manager.
2. Kalau belum, buka **Arduino IDE → Settings** di Mac, atau **File → Preferences** di Windows. Tambahkan URL di bawah ke **Additional Boards Manager URLs**, lalu buka **Boards Manager**, cari **esp32**, dan install paket dari **Espressif Systems**. [Panduan Espressif](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html)

   ```text
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```
3. Dari Settings atau Preferences, lihat lokasi **Sketchbook**. Copy folder **`libraries/SentraF5Bench`** dari ZIP ke folder **`libraries`** di dalam Sketchbook. Buat folder `libraries` kalau belum ada. Struktur akhirnya harus `<Sketchbook>/libraries/SentraF5Bench/library.properties`, dengan folder `src` di sebelah file itu. [Lokasi Sketchbook Arduino](https://support.arduino.cc/hc/en-us/articles/4412950938514-Open-the-Sketchbook-folder)
4. Simpan informasi sketch dan versi firmware yang sedang dipakai kedua board. Klik **✓ Verify** untuk compile saja dan **→ Upload** untuk menulis sketch bench ke board. Setelah bench, versi firmware yang dibutuhkan tim bisa di-upload kembali. Kalau William ingin compile dari Mac sendiri, **Verify** bisa dilakukan setelah memilih jenis board, tanpa menghubungkan board fisik. [Cara upload sketch](https://support.arduino.cc/hc/en-us/articles/4733418441116-Upload-a-sketch-in-Arduino-IDE)

## 3. Upload receiver dan ambil MAC

1. Colok **ESP32 tongkat** ke laptop dengan kabel USB data. Buka **`f5_receiver/f5_receiver.ino`** dari folder hasil extract.
2. Pilih **ESP32 Dev Module** kalau sesuai board tim dan pilih port USB ESP32 tongkat. Klik **→ Upload**.
3. Buka **Serial Monitor** pada port itu dan set **115200 baud**. Kalau baris awal kelewat, tekan tombol **EN/RST** pada ESP32 tongkat saat Serial Monitor terbuka.
4. Salin seluruh baris yang diawali `F5 RECEIVER STA_MAC=`. Contoh tampilan berikut menggunakan alamat contoh.

   ```text
   F5 RECEIVER STA_MAC=24:6F:28:12:34:56 channel=6
   F5 LINK=UNKNOWN waiting for sender
   ```

   `STA_MAC` adalah alamat Wi-Fi milik board receiver. ESP32-CAM akan memakai alamat itu untuk mengirim paket ke **ESP32 tongkat**. Status `UNKNOWN waiting for sender` wajar saat kamera belum mengirim paket.

## 4. Isi MAC dan upload sender

1. Buka **`f5_dummy_sender/f5_dummy_sender.ino`**. Cari `RECEIVER_MAC` di bagian atas.
2. Isi enam byte dengan alamat yang benar-benar muncul di Serial Monitor **ESP32 tongkat**. Misalnya, untuk MAC `24:6F:28:12:34:56`, barisnya jadi seperti ini.

   ```cpp
   constexpr uint8_t RECEIVER_MAC[6] = {0x24, 0x6F, 0x28, 0x12, 0x34, 0x56};
   ```
3. Hubungkan **ESP32-CAM** lewat MB programmer. Pilih board **AI Thinker ESP32-CAM** kalau sesuai modul tim, lalu cek port milik kamera sebelum klik **→ Upload**. Kalau dua board sama-sama terpasang, cocokkan port dengan board yang baru dicolok.
4. Kamera akan mulai kirim paket dummy. Untuk cek sisi kamera, buka Serial Monitor kamera di **115200 baud**. Baris `TX ... queued` menunjukkan sender sudah memasukkan paket ke antrean kirim. Bukti paket sampai ada pada baris `RX` di Serial Monitor **ESP32 tongkat**.

## 5. Jalankan bench test

Mulai dengan **hotspot mati**, kedua board berdekatan, dan Serial Monitor terbuka pada port **ESP32 tongkat**. Kedua sketch memakai channel **6**.

| Aksi | Hasil yang diharapkan di Serial Monitor tongkat |
| --- | --- |
| Nyalakan tongkat dulu | `F5 LINK=UNKNOWN waiting for sender` |
| Nyalakan ESP32-CAM | `F5 LINK=LIVE`, lalu kira-kira satu baris `RX` per detik |
| Biarkan sekitar 30 paket masuk | `seq` naik satu per paket dan `missed=0` pada rangkaian yang lancar |
| Matikan **ESP32-CAM** minimal 3 detik. Biarkan tongkat tetap menyala | `F5 LINK=UNKNOWN packet timeout` sekitar 2 detik setelah paket terakhir |
| Nyalakan lagi **ESP32-CAM** | `F5 LINK=LIVE` lagi, lalu `RX` muncul kembali dan paket pertama dari sesi baru punya `new_boot=1` |

Simpan satu log atau tangkapan layar yang memperlihatkan ketiga fase **paket masuk → timeout → paket masuk lagi**. Catat model board, versi paket ESP32, dan apakah ada nilai `missed` di atas 0. Kalau ada gap, simpan log-nya dan ulangi sekali dengan posisi board tetap.

## 6. Kalau tersendat

| Yang muncul | Cek pertama |
| --- | --- |
| `SentraF5Bench.h: No such file or directory` | Cek bahwa folder library lengkap ada di Sketchbook dan restart Arduino IDE |
| Port kosong atau upload gagal | Cek kabel bisa transfer data, board dan port sudah sesuai, lalu simpan teks error lengkap |
| Serial kosong atau teks acak | Pilih port yang benar, set **115200**, lalu tekan **EN/RST** |
| `ERROR configure RECEIVER_MAC` | Isi MAC receiver di sketch sender dan upload lagi ke kamera |
| `STA_MAC=UNAVAILABLE` | Pembacaan alamat dari driver Wi-Fi gagal. Catat baris `ERROR` kalau ada. Kalau alamat fisik board tongkat sudah dipastikan lewat esptool, pakai alamat itu untuk uji kirim dan cek apakah ada baris `RX` |
| Kamera tampil `TX ... queued`, tongkat tetap `UNKNOWN` | Cocokkan alamat di `RECEIVER_MAC` dengan `STA_MAC` tongkat, cek kedua boot log tampil `channel=6`, dan pastikan kedua board tetap menyala |

## 7. Setelah hasilnya ada

- Kalau paket masuk, timeout terjadi, dan kamera pulih, lanjutkan ke **output model F5 asli**. Uji juga **hotspot/MQTT** di channel Wi-Fi yang benar sebagai skenario berikutnya.
- Kalau salah satu tahap gagal, kirim log dari board yang terkait dan info tahap yang gagal supaya bisa direproduksi.
- Saat panduan ini disiapkan, **tes logika paket dan simulasi lokal sudah lulus**. Compile dengan Arduino ESP32 dan tes antar-board fisik masih menunggu hasil bench.
