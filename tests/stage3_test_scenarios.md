# Skenario pengujian Stage 3 (draf)

Owner: Stanley. Untuk laporan Stage 3 bagian *Hasil Pengujian*, jadi ditulis dalam Bahasa Indonesia.

> **Draf, 30 Nov 2026.** Model Stage 3 belum diputuskan (keputusan Rab 2 Des): *ground classifier* (HC-SR04 + MPU6050) atau kamera *guiding block* (ESP32-CAM). Skenario di bawah berlaku untuk keduanya; "kelas" berarti tiga kelas model yang dipilih. Payload mengikuti **draf C3 v5** (`dashboard/stage3_common.py`), yang belum disetujui keempat anggota.

**Aturan:** kolom *Hasil aktual* dan *Status* hanya diisi dari percobaan nyata. Belum dijalankan = `[TBD — jalankan]`. Tidak ada hasil yang dikarang (AGENTS.md §7). Data dari `fake_publisher_v5.py` atau mode simulasi hanya menguji alur dashboard, **bukan** bukti perangkat; tulis sumber datanya di setiap hasil.

Kategori wajib dari guideline Stage 3: perubahan input sensor, respons model AI, respons aktuator, dashboard (update real-time, grafik berjalan). Bukti: foto, video atau tulisan.

## Ringkasan

| Kasus uji | Kategori guideline | Fitur | Jenis | Bisa diuji sebelum alat jadi? |
|---|---|---|---|---|
| T1 | Perubahan input sensor | F1 / F5 | Normal | Tidak |
| T2 | Respons model AI | F1 / F5 | Normal | Tidak |
| T3 | Respons aktuator | F2 | Normal | Tidak |
| T4 | Dashboard | F4 | Normal | Alur saja (`fake_publisher_v5.py`) |
| T5 | Dashboard | F4 | Abnormal: tongkat terputus | Alur saja (`fake_publisher_v5.py`) |
| T6 | Respons aktuator | F2 | Abnormal: tanpa jaringan | Tidak |
| T7 | Respons aktuator + dashboard | F3 | Abnormal: tombol darurat | Alur saja (`--help-at`) |
| T8 | Dashboard | F4 | Tanpa MQTT (mode simulasi) | Ya |
| T9 | Dashboard | F4 | Abnormal: pesan rusak atau asing | Ya |
| T10 | (opsional) | F6 | Asisten LLM | Tidak |

Prioritas jika waktu sempit: **T1, T2, T3, T4** (wajib guideline), lalu T6 dan T7.

## Detail

Cara menjalankan T5, T8 dan T9 tanpa alat (dengan `fake_publisher_v5.py`): lihat `dashboard/README.md`. Uji otomatis untuk pemeriksaan pesan: `python -m pytest -q test_stage3_common.py` di `dashboard/`.

| Kasus uji | Langkah | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| T1 | Arahkan alat ke kondisi tiap kelas secara bergantian (mis. lantai datar → tepi/blok peringatan → halangan/blok garis) | Nilai sensor (atau gambar kamera) berubah di Serial dan di dashboard | [TBD — jalankan] | [TBD] |
| T2 | Jalankan rute uji dengan minimal 10 contoh per kelas, catat kelas sebenarnya | Prediksi sesuai kelas; catat akurasi per kelas dan bandingkan dengan target di PRD | [TBD — jalankan] | [TBD] |
| T3 | Picu setiap kelas; teman dengan mata tertutup memegang alat | Pola buzzer/LED/OLED sesuai kelas; teman menyebut kelas dengan benar 10 dari 10 kali; OLED menampilkan kelas yang sama | [TBD — jalankan] | [TBD] |
| T4 | Jalankan T2 dengan dashboard (`streamlit run app.py`) terbuka | Status baru tiba ≤ 2 s; grafik riwayat prediksi bergerak; event `CLASS_CHANGED` tercatat di tabel Events dan CSV | [TBD — jalankan] | [TBD] |
| T5 | Saat dashboard terbuka, matikan Wi-Fi atau daya alat, lalu nyalakan lagi | *No data* setelah 6 s; *Offline* saat Last Will (`device/online` = `0`) tiba; kembali *Online* setelah status baru | **Alur saja, data dari `fake_publisher_v5.py` (bukan alat)**, 30 Nov 19:29–19:33: proses dijeda (SIGSTOP, sama dengan Ctrl+Z) → *No data* 7 s setelah status terakhir, koneksi dashboard ke broker tetap *Connected*; Last Will tiba 45 s setelah status terakhir → *Offline*; proses dilanjutkan (SIGCONT) → *Online* lagi; proses dimatikan paksa (SIGKILL) → *Offline* dalam 1 s. Grafik riwayat menampilkan celah selama jeda. Bukti: `results/2026-11-30_dashboard-stage3/`. **ESP32 asli dengan sketsa uji koneksi (bukan firmware tim)**, 2 Des 12:42–12:44: USB dicabut → *No data* (terlihat pada 11 s; ambang 6 s); Last Will tiba 45 s setelah status terakhir → *Offline*; USB dipasang lagi → *Online* dalam 10 s sejak menyala. Bukti: `results/2026-12-02_real-esp32-mqtt/` | Lulus (alur saja; jalur MQTT dengan ESP32 asli); uji dengan firmware tim di tongkat [TBD — jalankan] |
| T6 | Ulangi T3 dengan Wi-Fi alat dimatikan | Pola alarm sama seperti T3: alarm tidak menunggu jaringan | [TBD — jalankan] | [TBD] |
| T7 | Tahan tombol darurat 3 s (online dan offline); lalu tekan singkat < 3 s | Konfirmasi lokal di alat; saat online dashboard menampilkan *Emergency* ≤ 2 s; tekan singkat tidak memicu apa pun. Cara mengakhiri bantuan (dan konfirmasi dari pendamping) belum diputuskan: menunggu C3 v5 (`STAGE3.md` §11); langkah uji untuk itu ditambahkan setelah diputuskan | [TBD — jalankan] | [TBD] |
| T8 | Jalankan `streamlit run app.py -- --sim` tanpa broker | Tampilan langsung, prediksi, grafik riwayat dan tabel event berjalan; status menulis *Simulation* | 30 Nov 19:09: mode *Simulation* dipilih di sidebar dashboard yang sedang berjalan (jalur kode sama dengan `--sim`; Wi-Fi tetap menyala tetapi tidak dipakai). Status *Online · Simulation · no broker needed*; kartu prediksi, tabel bacaan, grafik riwayat dan tabel Events berjalan; data diberi label simulasi. Bukti: `results/2026-11-30_dashboard-stage3/` | Lulus |
| T9 | Kirim ke `sic8/fahhh/device/status`: JSON rusak, `device_id` lain, kelas tidak dikenal, `confidence` > 1 | Dashboard tidak berubah; hitungan *Ignored* bertambah satu per pesan | **Alur saja, data dari `fake_publisher_v5.py --send-invalid` (bukan alat)**, 30 Nov 22:10–22:14: 4 pesan (JSON rusak, `unit-99`, kelas `FLYING_CARPET`, `confidence` 1,5) → footer *Ignored 4*, dihitung dari 0 sejak dashboard dinyalakan 22:08:21. Tidak ada satu pun yang masuk log CSV; tabel Events tetap berjalan normal. Bukti: `results/2026-11-30_dashboard-stage3/t9_ignored-4.png` | Lulus (alur saja) |
| T10 | (Hanya jika F6 dibangun) Tanya asisten mengapa alat memberi peringatan; ulangi saat alat offline | Jawaban hanya memakai nilai yang benar-benar ada; saat data tidak ada, asisten mengatakannya | [TBD — jalankan] | [TBD] |
