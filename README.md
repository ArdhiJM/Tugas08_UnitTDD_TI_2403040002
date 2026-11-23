# Tugas 08 — Pengujian Unit dan TDD (`submitEnrollment` Portal KRS)

- **Nama:** Ardhi Jamil Muchtar
- **NPM:** 2403040002
- **Kelas:** S1 Teknik Informatika (TI)
- **Mata Kuliah:** IF21W0504 — Verifikasi dan Validasi Perangkat Lunak
- **Versi Spesifikasi Kasus:** Paket Kasus U8 v1.0 (Adaptasi Enrollment Kata AE-06)

## Kebutuhan Runtime & Dependensi

- **Bahasa & Runtime:** Python 3.10 atau lebih baru (diuji pada Python 3.10.16).
- **Test Runner:** `unittest` (pustaka standar bawaan Python — tanpa dependensi eksternal maupun akses internet).
- **Version Control:** Git (riwayat commit penuh tersedia pada direktori `.git/`).

## Langkah Instalasi / Persiapan Salinan Bersih

Karena seluruh kode produksi dan pengujian hanya menggunakan pustaka standar Python (`json`, `unittest`), tidak diperlukan unduhan paket pihak ketiga:

```bash
# 1. Ekstrak arsip ZIP dan masuk ke direktori proyek
cd Tugas08_UnitTDD_TI_2403040002

# 2. Verifikasi versi Python dan riwayat Git
python3 --version
git log --oneline
```

## Perintah Menjalankan Pengujian

1. **Menjalankan Seluruh Suite Unit Test (Clean Run):**
   ```bash
   python3 -m unittest discover -s tests -v
   ```

2. **Menjalankan Satu Skenario Test Spesifik (contoh: UT03 Konflik Payload):**
   ```bash
   python3 -m unittest tests.test_submit_enrollment.TestSubmitEnrollmentU8.test_UT03_same_key_different_classId_returns_conflict -v
   ```

3. **Menjalankan Seluruh Suite dengan Urutan Acak (Verifikasi Independensi Fixture):**
   ```bash
   python3 scripts/run_shuffled.py
   ```

4. **Menjalankan Mutation Testing (U8-R05 Fingerprint Check) & Pemulihan Otomatis:**
   ```bash
   python3 scripts/run_mutation_check.py
   ```

## Batas Unit & Asumsi Kontrak (U8-R08)

- **Isolasi Dependensi:** Seluruh port eksternal (`idempotency`, `seat`, `enrollment`) digantikan oleh *in-memory test doubles* (`FakeIdempotencyPort`, `FakeSeatPort`, `FakeEnrollmentPort`) yang diinstansiasi ulang pada `setUp()` di setiap metode pengujian.
- **Batas Sekuensial (U8-R08):** Sesuai kontrak U8 v1.0, seluruh pemanggilan berlangsung secara berurutan (*single-threaded sequential*). Unit test ini **tidak** membuktikan atomisitas transaksi basis data nyata, *unique constraint* pada storage persisten, maupun pencegahan *race condition* pada permintaan paralel (*concurrent requests*). Pengujian aspek tersebut berada di ranah pengujian integrasi dan konkurensi.

## Pernyataan Penggunaan Bantuan AI

- **Bagian yang dibantu:** Penyusunan kerangka awal *in-memory test doubles*, penulisan skrip otomasi uji urutan acak (`scripts/run_shuffled.py`), skrip verifikasi mutasi (`scripts/run_mutation_check.py`), serta penyusunan struktur laporan DOCX.
- **Cara memeriksa kode:** Setiap aturan U8-R01 hingga U8-R08 diverifikasi secara manual terhadap kontrak tugas, diuji melalui siklus TDD bertahap yang tercatat dalam riwayat Git (`.git`), dijalankan pada dua kali *clean run* serta satu kali *shuffled run*, dan diuji kekuatan assertion-nya dengan mutasi penghapusan pengecekan `fingerprint`.
