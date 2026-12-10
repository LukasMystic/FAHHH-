# Tes ESP32-CAM dengan model F5 E2b

Pakai tes ini untuk memastikan hasil klasifikasi kamera yang asli sampai ke ESP32 tongkat lewat ESP-NOW. Tes dummy sebelumnya sudah menunjukkan paket masuk, status timeout saat kamera mati, dan penerimaan pulih setelah kamera menyala lagi.

## Setup

1. Buka folder ini dari checkout repo atau ekstrak paket bench. Receiver yang sudah terpasang di ESP32 tongkat bisa dipakai untuk tes ini. Buka Terminal tongkat di **115200 baud**.
2. Di laptop yang dipakai upload, pasang folder `libraries/SentraF5Bench` ke folder `libraries` pada Arduino Sketchbook. Kalau ada versi sebelumnya, pakai salinan dari checkout atau paket yang sama dengan sketch.
3. Di Arduino IDE pilih **Sketch → Include Library → Add .ZIP Library**. Pilih `model/SIC_8_inferencing.zip` dari paket bench atau unduh [export E2b MobileNetV1 0.25 int8 EON dari PR #25](https://github.com/LukasMystic/FAHHH-/blob/7c4130c/ml/f5/edge_impulse/SIC_8_inferencing.zip).
4. Buka **`f5_camera_sender/f5_camera_sender.ino`**. Pilih **AI Thinker ESP32-CAM** dengan PSRAM aktif, lalu pilih port kamera. Dengan programmer dan port yang sama seperti tes terakhir, coba upload di **115200** jika ada pilihan Upload Speed. Cocokkan `RECEIVER_MAC` dengan ESP32 tongkat yang dipakai.
5. Nyalakan kedua board. Di log kamera, cari `F5 E2b ready`, diikuti baris `TX`. Di log tongkat, cari `F5 LINK=LIVE` dan baris `RX`. Log `TX ... queued` menunjukkan firmware memasukkan paket ke antrean kirim. Baris `RX` mengonfirmasi paket diterima.

## Tes foto

- Gunakan area tes terkendali. Ambil beberapa observasi dengan contoh permukaan yang kelasnya sudah diketahui. Tahan posisi kamera beberapa frame sebelum mengganti contoh.
- Uji perubahan dari `LINE_BLOCK` ke `WARNING_BLOCK`. Rekam perubahan permukaan dan log kamera atau tandai waktunya pada clock yang sama agar waktu respons bisa diukur.
- Log kamera menampilkan `frame_ms` untuk waktu mulai pengambilan gambar hingga paket dimasukkan ke antrean kirim. Log tongkat menampilkan `rx_ms` untuk mengukur jarak antar-paket. Keduanya menggunakan clock masing-masing.
- Jika tongkat sering tampil `UNKNOWN` walau kamera menyala, salin `frame_ms`, selisih `rx_ms` antar-paket, dan pesan `ERROR`. Timeout receiver bench adalah 2 detik sejak paket valid terakhir.

## Pemrosesan dan format data

Kamera mengambil JPEG VGA seperti foto training dan mengubah seluruh frame ke **96×96** dengan mode **Squash**. Model E2b menghasilkan empat skor. Firmware menggunakan rata-rata hingga tiga foto terakhir dan memilih kelas dengan rata-rata tertinggi, tanpa threshold 0.6. Log Serial receiver baru menampilkan kode yang bisa dipakai publisher sebagai `predicted_class`.

| Indeks ESP-NOW | Label model | Kode untuk MQTT |
| --- | --- | --- |
| 0 | `line_block` | `LINE_BLOCK` |
| 1 | `plain_floor` | `PLAIN_FLOOR` |
| 2 | `train_crossing` | `TRAIN_CROSSING` |
| 3 | `warning_block` | `WARNING_BLOCK` |

Payload masih kompatibel dengan receiver bench sebelumnya. Empat skor yang ikut terkirim adalah rata-rata dalam satuan per seribu, dengan urutan tabel. `confidence` untuk payload dashboard nantinya adalah skor rata-rata kelas terpilih dibagi 1000 jika dibaca dari paket. Firmware bench saat ini menerima dan mencetak data ke Serial. Integrasi publisher MQTT perlu diuji bersama versi dashboard yang sudah mengenali `TRAIN_CROSSING`.

Akurasi **73,5%** dan recall `WARNING_BLOCK` **87%** berasal dari evaluasi offline PR #25. Ukur ulang cadence kamera dan transisi kelas pada board.
