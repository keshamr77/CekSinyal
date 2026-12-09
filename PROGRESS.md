# PROGRESS — CekSinyal

Untuk melanjutkan di sesi baru: "baca PROGRESS.md dan lanjutkan". Spesifikasi utama tetap `CLAUDE.md`.
Branch kerja: `pengembangan-m1-m7` (dibuat dari `main`; gabungkan dengan `git checkout main && git merge --ff-only pengembangan-m1-m7`).

## Langkah berikutnya (per 2026-11-18)

1. Commit + PR fitur "Beranda level 1-5" (masukan dosen #1) lalu merge ke `main` (Streamlit Cloud ikut ter-deploy).
2. Masukan dosen #2: **mode tanpa kabel**. Menunggu keputusan topologi:
   (a) HP jadi hotspot, laptop ikut hotspot (`adb tcpip` + `adb connect`; speedtest tetap seluler),
   (b) satu access point bersama/Wi-Fi kos (Wireless debugging Android 11+; speedtest = Wi-Fi kos, dicatat terpisah,
   "Sel padat" tidak tersedia), atau (c) keduanya.
3. Ditanyakan ke dosen: apakah kualitas Wi-Fi kos ikut diukur (RSSI, band/kanal, AP sekitar, ping ke router vs internet,
   jitter, kecepatan) dengan diagnosis sendiri, atau proyek tetap fokus seluler.
4. Uji manual dual-SIM di S22 (lihat bagian "HP dual-SIM") dan uji manual Beranda (lihat bagian dashboard).
5. Opsional: kosongkan `cell_id` palsu (=1) pada ±100 sampel awal S22 di SQLite (dengan backup).

## Status milestone

| # | Isi | Status |
|---|---|---|
| M1 | Identitas sel satu blok, band dari EARFCN, `fix-band` | selesai |
| M2 | Diagnosis (`diagnosis/rules.py`, `engine.py`, `diagnose [--rerun]`) | selesai |
| M3 | `interfaces` + speedtest ringan/penuh | selesai (perlu uji manual dengan tethering) |
| M4 | `report --kos` (Markdown + HTML) | selesai |
| M5 | Uploader Google Sheets (store-and-forward) | selesai (perlu uji manual dengan spreadsheet asli) |
| M6 | Bot Telegram (alert + ringkasan harian) | **dihapus dari cakupan** (2026-12-04, lihat bagian di bawah) |
| M7 | `run`, `selftest`, README lengkap | selesai (perlu uji manual dengan perangkat asli) |

## Bot Telegram dihapus (2026-12-04)

Alasan: keputusan tim di laporan Progress Prototyping Tahap IV (4 Des 2026). Pengguna membaca dashboard web (Beranda
level 1–5), dan alat yang berhenti sudah ditandai di dashboard ("Alat ukur diam"), jadi alert/ringkasan Telegram tidak
lagi dibutuhkan. Catatan M6 di bawah dibiarkan sebagai riwayat.

Yang dihapus: paket `ceksinyal/bot/` dan `tests/test_bot.py`; bagian bot di `run` (juga dari daftar bagian tidak aktif);
cek "bot Telegram" dan `--send-test` di `selftest`; perintah `summary`; `TelegramConfig`, `ENV_TELEGRAM_*`, dan validasi
`daily_summary_time` di `config.py`; bagian telegram di `config.example.yaml` dan `.env.example`
(`.streamlit/secrets.toml.example` tidak punya bagian telegram); teks bot di README, CLAUDE.md, bantuan CLI, docstring.
Dependensi: tidak ada yang dihapus (`requests` tetap dipakai speedtest; bot tidak punya dependensi khusus).

Keputusan desain (kompatibilitas):
- **Config lama**: loader tidak pernah memeriksa bagian tingkat atas yang tidak dikenal (hanya kunci tak dikenal di
  dalam bagian yang dikenal), jadi `telegram:` sebenarnya akan diabaikan diam-diam. Supaya anggota tahu bagian itu boleh
  dihapus, `config._warn_legacy` mencetak **satu** baris peringatan kalau config.yaml punya `telegram:` dan/atau `.env`
  masih berisi `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` yang tidak kosong. Nilai token tidak pernah ikut dicetak.
  `.env` lama dengan variabel kosong (salinan `.env.example` lama) tidak memicu peringatan. Bukan error.
- **Database**: tabel `events` dan kolom `events.notified` tidak diubah dan tidak dimigrasi. Diagnosis tetap menulis
  `signal_lost`/`diagnosis_changed` dengan `notified` seperti dulu (0, atau 1 untuk jendela > 30 menit), supaya data
  dan perilaku identik dengan DB lama; collector tetap menulis `collector_error`.
- **Baris lama `daily_summary`**: konstanta `db.EVENT_DAILY_SUMMARY` dipertahankan (dipakai penyaring). Uploader sudah
  hanya mengirim tiga tipe event, dashboard hanya memuat tipe di `EVENT_LABELS`, laporan memilih tipe secara eksplisit,
  jadi baris lama tidak dikirim/ditampilkan dan tidak membuat error. Tidak perlu kode baru.
- Perilaku collector, speedtest, diagnosis, uploader, report, dan dashboard tidak berubah.

Verifikasi (2026-12-04, laptop Windows ini):
- `pytest`: 408 lulus. `tests/test_bot.py` dihapus; `test_run_selftest.py` diperbarui (bagian `run` tanpa bot, selftest
  tanpa cek bot, `summary`/`--send-test` ditolak argparse, `--help` tanpa bot/summary); `test_config_db.py` mendapat dua
  tes kompatibilitas (config + .env lama → tepat satu peringatan tanpa token; .env kosong → tanpa peringatan);
  `test_dashboard_app.py` memastikan baris `daily_summary` di DB sintetis tidak tampil.
- `grep -ri telegram` di kode, tes, README, CLAUDE.md, dan file contoh: hanya peringatan kompatibilitas di
  `config.py` dan tes kompatibilitasnya / tes yang memastikan teks bot tidak muncul.
- `python -m ceksinyal --help`: tanpa `summary` dan tanpa bot. `selftest` (config + DB sementara, adb asli, tanpa HP):
  tidak ada baris bot; satu GAGAL yang memang diharapkan ("HP tidak terhubung"). Uji asap `run` (config + DB sementara,
  tanpa HP, berhenti setelah 6 detik): aktif collector + diagnosis, dua bagian tidak aktif (speedtest, uploader Sheets)
  beserta alasannya, berhenti rapi.
- `config.example.yaml` versi lama (masih berisi `telegram:`) dimuat dengan satu peringatan; `config.yaml` lokal
  (tanpa `telegram:`, `.env` dengan variabel kosong) dimuat tanpa peringatan.
- Dashboard (AppTest, mode sqlite, DB sintetis dengan event `daily_summary`) terbuka tanpa exception;
  `report` pada DB yang sama berhasil dan tidak memuat `daily_summary`.

## Rencana per milestone

### M1 — identitas sel / band
- Ubah: `collector/parser.py` (`_identity_blocks`, `_pick_identity`, `_identity`), `__main__.py` (`fix-band`).
- Baru: `fix_band.py`, `tests/test_identity.py`, `tests/test_fix_band.py`, fixture `real_infinix_android14_dualsim.*`.
- Dependensi baru: tidak ada.

### M2 — diagnosis
- Baru: `diagnosis/rules.py` (fungsi murni: sampel satu jendela → hasil), `diagnosis/engine.py` (jendela, baca/tulis DB, event,
  rekomendasi operator), `tests/test_diagnosis_rules.py`, `tests/test_diagnosis_engine.py`.
- Ubah: `config.py` (bagian `diagnosis:` = semua ambang), `db.py` (kolom `diagnoses.detail`), `__main__.py` (`diagnose`).
- Desain: jendela 10 menit pada kisi tetap (kelipatan 10 menit UTC), dihitung dari sampel nyata; jendela kosong di tengah data
  menjadi "Data kurang" (n=0). Setiap aturan punya status "tidak tersedia". `diagnose` = kejar jendela yang belum didiagnosis;
  `--rerun` = hapus hasil lama lalu hitung ulang semuanya.
- Dependensi baru: tidak ada.

### M3 — interfaces + speedtest
- Baru: `speedtest/light.py` (ping TCP + unduh ±1 MB), `speedtest/full.py` (`python -m speedtest --json --source`),
  `speedtest/runner.py` (jadwal 15/60 menit), `netif.py` (`interfaces`), test dengan mock.
- Ubah: `config.py` (`speedtest:`, `devices[].source_ip`), `__main__.py` (`interfaces`, `speedtest`).
- Dependensi baru: `psutil` (daftar interface; diminta CLAUDE.md), `requests` (unduhan + nanti Telegram),
  `speedtest-cli` (uji penuh; diminta CLAUDE.md).

### M4 — report
- Baru: `report/data.py` (kumpulkan statistik), `report/render.py` (Markdown + HTML satu file, grafik SVG inline tanpa
  pustaka), test.
- Ubah: `__main__.py` (`report --kos`). Dependensi baru: tidak ada.

### M5 — uploader
- Baru: `uploader/sheets.py`, test dengan klien palsu. Dependensi baru: `gspread` (diminta CLAUDE.md; diimpor hanya saat dipakai).

### M6 — bot (dihapus 2026-12-04)
- Baru: `bot/telegram.py` (klien `sendMessage`, pemroses event dengan batas 15 menit, ringkasan harian), test dengan mock.

### M7 — run + selftest
- Baru: `runner.py` (thread per bagian, berhenti rapi), `selftest.py`. README lengkap.

## Keputusan desain (default yang diambil tanpa bertanya)

### Umum
- Fixture Infinix di-rename dari `real_infinix_android14_dualsim.txt.txt` ke `.txt` (ekstensi ganda tidak sengaja).
- Commit di branch `pengembangan-m1-m7`, bukan langsung di `main`.

### M1
- Identitas sel diambil dari satu blok: skor kelengkapan (cell id, pci, arfcn yang valid) tertinggi; seri → urutan sumber
  NetworkRegistrationInfo PS > NRI CS > `mCellIdentity` > `mBarringInfo` > CellInfo registered.
- Kolom kosong di blok terpilih hanya diisi dari blok lain yang cell id-nya sama (dan valid). Kalau blok terpilih tidak punya
  cell id, tidak ada pengisian silang sama sekali (lebih baik kosong daripada tercampur).
- Band LTE: kalau EARFCN (dari blok terpilih atau cadangan `mChannelNumber`) ada di tabel `LTE_BANDS`, band = hasil hitung dari
  EARFCN, apa pun isi `mBands`. `mBands` hanya dipakai kalau EARFCN kosong atau di luar tabel.
- Logika satu-blok yang sama dipakai untuk NR, WCDMA, GSM (tanpa cek band untuk NR; tidak ada tabel NR-ARFCN).
- Tabel `LTE_BANDS` dicek terhadap 3GPP TS 36.101 Tabel 5.7.3-1: band 1 (0–599), 3 (1200–1949), 5 (2400–2649),
  8 (3450–3799), 40 (38650–39649) sudah benar; tidak ada yang diubah.
- `fix-band` juga mengisi band yang kosong kalau EARFCN-nya dikenal (dilaporkan sebagai "- → N"). Baris yang sudah
  di-upload tidak ditandai ulang.
- Tidak ada `expected.json` lama yang berubah.

### M2
- Jendela di kisi tetap 10 menit (UTC), bukan dihitung mundur dari "sekarang": hasil `--rerun` sama dengan mode langsung.
- "Data kurang" diperiksa paling dulu (n < 20), termasuk jendela kosong di tengah data (n=0). Setelah sampel terakhir
  tidak dibuat jendela lagi, jadi HP yang dicabut tidak menghasilkan baris "Data kurang" tanpa akhir.
- Hanya baris `raw_ok=1` yang dihitung; jumlah baris `raw_ok=0` dicatat di `detail`.
- Median RSRP/SINR butuh ≥ 5 nilai (`min_metric_samples`), kalau kurang → "tidak tersedia".
- SINR yang persis 0 di SEMUA sampel jendela → "tidak tersedia" (pelajaran Infinix SIM 2), bukan 0 dB.
- Aturan sel padat: kecepatan jendela = uji di jendela itu, atau uji terakhir dalam 20 menit (`speed_lookback_minutes`)
  karena uji ringan tiap 15 menit sedangkan jendela 10 menit. "Median harian" = 24 jam sebelum akhir jendela (bukan hari
  kalender), supaya rerun tidak memakai data masa depan.
- Handover: pakai `cell_id` kalau ada ≥ 2 nilai di jendela; kalau tidak, `earfcn`; kalau tidak ada → tidak tersedia.
  Nilai kosong dilewati (bukan pergantian). Kalau identitas terisi < 50% sampel, dicatat "batas bawah".
- Kolom baru `diagnoses.detail` (lewat `db.migrate()`), berisi catatan "tidak tersedia" dsb.
- Event: `signal_lost` saat hasil berubah menjadi "Sinyal putus", `diagnosis_changed` untuk perubahan lain (termasuk
  kembali ke Normal, dan diagnosis pertama kalau langsung bermasalah). Pembanding = hasil konklusif terakhir.
  Event dari jendela berumur > 30 menit langsung `notified=1`.
- Rekomendasi dua operator: porsi jendela Normal tertinggi, lalu median RSRP.
- Peringatan `kos` belum diisi dipindah dari saat config dibaca (muncul di semua perintah) ke `collect` (nanti juga
  `run`/`selftest`), dengan kotak peringatan yang mencolok.
- Config baru: `timezone_offset_hours` (bawaan 7 = WIB) untuk tampilan; data tetap UTC.

### M3
- "Ping" = waktu jabat tangan TCP ke `1.1.1.1:443` dari socket yang di-bind ke IP sumber (median 3 kali), bukan ICMP.
  Alasan: opsi dan bahasa keluaran `ping` berbeda per OS, dan mengikat IP sumber lewat socket sama di semua OS.
- Unduhan ringan: `requests` dengan adapter `source_address`, URL bawaan `https://speed.cloudflare.com/__down?bytes=1000000`
  (bisa diganti di config). Proxy sistem diabaikan (`trust_env=False`).
- Uji penuh: `python -m speedtest --json --secure --source <IP>` lewat interpreter yang sama (tidak bergantung PATH).
- HP tanpa `source_ip` DILEWATI (tidak diuji lewat koneksi bawaan laptop) karena hasilnya akan menyesatkan.
- Sebelum uji, `source_ip` dicek ada di laptop (psutil); kalau tidak → baris `ok=0` "IP sumber ... tidak ada di laptop".
- Uji ringan dianggap `ok=1` kalau unduhan berhasil; ping yang gagal hanya dicatat di `error`.
- Jadwal dari database: uji pertama ringan, uji penuh pertama satu selang (15 menit) kemudian, lalu tiap 60 menit;
  slot uji penuh menggantikan uji ringan. `full_interval_minutes: 0` mematikan uji penuh.
- Perintah tambahan di luar daftar CLAUDE.md: `speedtest [--full] [--no-save]` untuk uji sekali (berguna saat menyiapkan
  tethering).
- Dependensi baru: `psutil`, `requests`, `speedtest-cli`.

### M4
- Keluaran: `data/reports/laporan_<kos>_<YYYYMMDD-HHMM>.md` dan `.html` (folder `data/` sudah di-.gitignore).
- Grafik: SVG ditulis langsung oleh Python (tanpa matplotlib dsb.). Histogram satu warna; garis RSRP per operator dengan
  warna tetap per urutan operator (biru, oranye; sudah dicek aman untuk buta warna); linimasa diagnosis memakai POSISI
  baris untuk jenis diagnosis (bukan 7 warna, karena 7 warna status tidak bisa dibedakan penderita buta warna).
  HTML punya mode gelap otomatis dan tooltip (JS kecil di dalam file). Markdown memakai histogram teks.
- Deret RSRP diringkas (median per ember) kalau > 720 titik, dan diputus di jeda > max(60 detik, 6× interval).
- "Persentase waktu RSRP lemah" di ringkasan memakai −100 dBm (seperti ringkasan harian bot), berbeda dari ambang
  diagnosis cakupan lemah (−110 dBm).
- `report` menjalankan diagnosis yang tertunda dulu (bisa dimatikan `--no-diagnose`), jadi laporan tidak kosong kalau
  lupa menjalankan `diagnose`.
- Catatan keterbatasan per HP dideteksi dari data: cell_id/EARFCN/SINR kosong atau jarang, SINR selalu 0, baris versi
  lama (sinr_raw kosong) + pola salah skala, band tidak cocok EARFCN, jeda data, belum ada speedtest, rekaman < 1 jam,
  baris raw_ok=0.

### M5
- `uploaded=1` ditandai per batch tepat setelah `append_rows` batch itu berhasil; kegagalan apa pun (exception dari
  backend) menghentikan putaran itu tanpa menandai, dan tabel berikutnya menunggu putaran berikut.
- Jaminan "minimal sekali" (bisa ganda kalau jawaban API hilang setelah Sheets menerima); tidak ada dedup di sisi sheet.
- measurements: bawaan rata-rata per menit per HP (kunci: menit, kos, device_serial, operator). Semua baris sumber di
  menit itu ditandai ter-upload bersama. Menit yang sedang berjalan ditahan sampai selesai.
- Maksimal 20 batch per tabel per putaran (kuota tulis Sheets 60/menit); sisanya di putaran berikut.
- Scope service account hanya `spreadsheets` (tanpa Drive), jadi spreadsheet dibuka dengan ID, bukan nama.
- Sheets aktif hanya kalau `spreadsheet_id` DAN `GOOGLE_CREDENTIALS_FILE` ada; kalau tidak, `run` jalan tanpa upload.
- `gspread` diimpor saat dipakai saja, jadi perintah lain tetap jalan tanpa paket itu.
- Perintah tambahan: `upload` (kirim sekali sekarang).
- Dependensi baru: `gspread`.

### M6 (dihapus 2026-12-04; riwayat)
- Alert dikirim untuk: `diagnosis_changed` yang hasil barunya bermasalah (termasuk diagnosis pertama yang langsung
  bermasalah), `signal_lost`, dan semua `collector_error`. Kembali ke Normal tidak di-alert.
- Kunci batas frekuensi = (kos, operator, jenis alert); untuk perubahan diagnosis jenisnya memuat hasil baru, jadi
  "→ Interferensi" dan "→ Cakupan lemah" dihitung terpisah. `collector_error` satu kunci per operator apa pun isinya.
- Alert yang tertahan ditandai `notified=1` (tidak dikirim belakangan). Status batas frekuensi disimpan di memori
  (hilang kalau program di-restart).
- Gagal kirim → `notified=0`, berhenti di kegagalan pertama, dicoba lagi putaran berikut; event > 2 jam dibuang.
- Pesan teks polos (tanpa parse_mode) supaya isi `detail` tidak merusak format. Pesan memuat rincian jendela dari
  tabel `diagnoses` (dicocokkan lewat ts event = window_end) dan saran.
- Token: hanya dari lingkungan/.env, `repr=False` di dataclass, dan teks exception `requests` (yang memuat URL) disaring.
- Ringkasan harian: periode 00:00 lokal → saat kirim; penanda terkirim = event `daily_summary` (tipe event baru).
  "RSRP lemah" = `telegram.weak_rsrp_dbm` (−100).
- Perintah tambahan: `summary [--send] [--hours N]`.

### M7
- `run`: satu thread + satu koneksi SQLite (WAL) per bagian: collector (loop sendiri), diagnosis (cek tiap 60 detik),
  speedtest (cek tiap 30 detik), uploader (tiap `sheets.interval_minutes`), bot (tiap 30 detik). Setiap putaran
  dibungkus try/except; kalau error, bagian itu disiapkan ulang (koneksi baru) dan dicoba lagi.
- Berhenti: `threading.Event` dipakai sebagai `sleep` semua bagian, jadi Ctrl+C/SIGTERM langsung membangunkan semuanya.
  Thread ditunggu maksimal 10 detik (uji penuh speedtest yang sedang jalan ditinggal; thread daemon).
- Bagian opsional yang tidak dikonfigurasi dilewati dengan satu baris peringatan saat mulai, bukan error.
- `selftest`: status OK / GAGAL / PERINGATAN / LEWATI. `kos` belum diisi = GAGAL. Sheets/bot yang sama sekali tidak
  dikonfigurasi = LEWATI; dikonfigurasi setengah = GAGAL. Tidak menjalankan uji kecepatan (hanya cek IP sumber ada).
  `--send-test` mengirim satu pesan uji ke Telegram.
- `selftest` membaca tiap HP sekali (dumpsys) dan memberi PERINGATAN kalau cell_id/EARFCN tidak tersedia.

## Hasil verifikasi dengan data asli

### M1
- `parse_registry(real_infinix..., phone_id=0)` → LTE, rsrp −66, rsrq −10, sinr 10,0 (db), pci 50, cell_id 110079775,
  earfcn 1850, band 3. `phone_id=1` → LTE, rsrp −82, rsrq −12, sinr 0,0, pci 329, cell_id 102782025, earfcn 1625, band 3.
  `phone_id=2` → NONE (slot mati). Sama dengan angka yang diharapkan.
- `fix-band --dry-run`: Infinix 44 baris band 1 → 3; Xiaomi 158 baris ber-EARFCN, tidak ada yang salah.

### M2 (dijalankan pada SALINAN DB di folder sementara; `data/` tidak diubah)
- Xiaomi: `fix-sinr` mengoreksi 263 dari 750 baris (median 6,0 → 4,5 dB); `fix-band` 0 baris. `diagnose --rerun`:
  15 jendela = 13 Normal + 2 Data kurang. TIDAK ada Interferensi (perkiraan awal: mungkin Interferensi 15:30–15:50 WIB).
  Penjelasan: jeda collector ternyata 15:34:14–15:49:27 WIB, persis di rentang itu. Jendela 15:30 hanya punya 26 sampel
  (15:30–15:34) dengan median SINR +1,1 dB (> 0), dan jendela 15:40 hanya 4 sampel (median −2,25 dB) sehingga "Data
  kurang". SINR memang turun negatif tepat sebelum dan sesudah jeda (−0,8 … −8,3 dB pada ±10 sampel), tetapi tidak cukup
  lama untuk menggeser median satu jendela. Median SINR terendah per jendela: 1,1 dB (15:30) dan 1,2 dB (16:50).
  Handover: jendela 15:50–16:20 dihitung dari EARFCN (0 pergantian), jendela lain "tidak tersedia". Kecepatan: tidak
  tersedia (belum ada speedtest). Catatan: 76 baris SINR bernilai 5/7/−3 ambigu dan tidak dikoreksi `fix-sinr`.
- Infinix: 2 jendela. 23:10 WIB = Data kurang (hanya 18 sampel karena rekaman mulai 23:16:41), 23:20 = Normal
  (26 sampel, median RSRP −65 dBm, SINR 12 dB, 0 pergantian cell_id). Jadi "Normal" sesuai perkiraan untuk jendela yang
  cukup datanya.

### M4 (laporan dari salinan kedua DB asli, dicek isinya dan tampilan HTML-nya lewat tangkapan layar)
- Xiaomi "Garden House": 750 sampel, 2 jam 20 menit, median RSRP −91 dBm (rentang −100…−88), median SINR 4,5 dB, 0%
  RSRP < −100, 13 Normal + 2 Data kurang, jeda 15 menit terlihat sebagai garis putus dan tercatat di keterbatasan,
  "cell_id disembunyikan, EARFCN 21% sampel", "487 sampel versi lama". Band: 592 sampel tanpa band, B3 98, B40 60. Masuk akal.
- Infinix "belum-diatur": catatan kos belum diisi muncul di atas; keterbatasan: belum ada speedtest, rekaman hanya 7 menit.

### M7 (uji asap di laptop ini, config dan database sementara, tanpa HP)
- `selftest`: adb ditemukan, 0 HP → "HP GAGAL", Sheets/bot LEWATI, kode keluar 1. `run`: bagian aktif collector +
  diagnosis, tiga bagian lain dilaporkan tidak aktif beserta alasannya, collector mulai. Belum dicoba dengan HP asli.

## Perlu uji manual (oleh tim, dengan perangkat asli)

- [ ] M1: `probe` di Infinix sekarang menampilkan band 3; jalankan `fix-band` pada DB Infinix yang asli (ada backup otomatis).
- [ ] M3: `interfaces` dengan USB tethering menyala: interface HP muncul dan diberi tanda; isi `source_ip`.
- [ ] M3: `speedtest` dan `speedtest --full` lewat tethering (Wi-Fi HP mati). Pastikan trafik benar-benar lewat HP:
      bandingkan dengan Wi-Fi laptop menyala/mati, dan lihat pemakaian data di HP.
- [ ] M3: dua HP tethering bersamaan di satu laptop: tiap `source_ip` mengukur operator yang benar.
- [ ] M3: di Linux/Orange Pi, cek apakah perlu policy routing supaya `source_ip` keluar lewat interface tethering.
- [ ] M3: URL unduhan bawaan (Cloudflare) bisa diakses dari semua operator; kalau tidak, ganti `speedtest.download_url`.
- [ ] M3: perkiraan pemakaian kuota uji penuh per jam; matikan (`full_interval_minutes: 0`) kalau terlalu boros.
- [ ] M7: `selftest` dengan HP asli di tiap laptop anggota (Windows/macOS/Linux): semua OK.
- [ ] M7: `run` ≥ 2 jam dengan 1 HP, lalu dengan 2 HP: tidak ada error di log, jendela diagnosis muncul tiap 10 menit,
      speedtest sesuai jadwal, baris masuk Sheets, kejadian tampil di dashboard.
- [ ] M7: Ctrl+C saat `run` (termasuk saat uji penuh berjalan): berhenti rapi, data terakhir tersimpan.
- [ ] M7: cabut-pasang HP dan matikan-nyalakan internet saat `run`: bagian lain tetap jalan, pulih sendiri.
- [ ] M7: laptop sleep/lid tertutup saat `run`: cek perilaku setelah bangun (jendela "Data kurang" diharapkan).
- [ ] M7: Orange Pi/Linux: jalankan sebagai layanan (systemd), SIGTERM berhenti rapi.
- [ ] M5: buat service account + spreadsheet bersama, isi `.env`/config, jalankan `upload`: tab dan judul kolom dibuat,
      baris masuk, dan `uploaded` menjadi 1 di SQLite.
- [ ] M5: matikan internet saat `run`, nyalakan lagi: baris tertunda terkirim semua, tidak ada yang hilang.
- [ ] M5: dua laptop (dua kos) mengirim ke spreadsheet yang sama bersamaan.
- [ ] M5: jalan seharian: cek tidak kena batas kuota API (429) dengan interval 5 menit.
- [ ] M4: buka laporan HTML di HP dan cetak ke PDF; cek terbaca oleh orang non-teknis (pemilik kos).
- [ ] M4: laporan dengan dua operator di kos yang sama dan data ≥ 1 hari (grafik garis 2 warna, sumbu waktu berhari-hari).
- [ ] M2: jalankan `diagnose` pada data ≥ 1 jam dari dua operator di kos yang sama dan cek rekomendasi operatornya masuk akal.
- [ ] M2: kalibrasi ambang (`diagnosis.*`) dengan lembar validasi; setelah diubah jalankan `diagnose --rerun`.
- [ ] M1: `probe` di HP lain (Samsung/Oppo/Vivo, dan HP 5G) lalu tambahkan fixture `real_*.txt`.

## HP dual-SIM: dua slot sekaligus (2026-11-18)

Keputusan desain:
- Config: serial yang sama boleh ditulis dua kali, masing-masing dengan `phone_id` (wajib, berbeda) dan operator sendiri.
  Dipilih daripada sintaks baru (`phone_ids: [0, 1]`) karena tiap slot memang butuh operator, sinr_unit, dan source_ip sendiri.
- Kolom `device_serial` = `SERIAL/sim1` / `SERIAL/sim2` hanya untuk HP yang ditulis dua kali (`DeviceConfig.key`).
  Dengan begitu skema SQLite, kolom Sheets, agregasi per menit, diagnosis per operator, laporan, dan dashboard tidak
  perlu kolom baru. HP satu entri tetap memakai serial biasa (data lama tetap satu seri).
- Collector membaca `dumpsys` sekali per HP fisik (`Config.device_serials()`), lalu `_store_slot` per entri. `max_devices`
  menghitung HP fisik. HP putus -> satu event per operator.
- Validasi: `source_ip` hanya di satu slot per HP, dan satu `source_ip` tidak boleh dipakai dua entri (hasil uji akan dicatat
  untuk operator yang salah). Slot tanpa `source_ip` di HP dual-SIM: speedtest dan selftest memberi keterangan
  "bukan SIM data" (selftest: LEWATI), bukan peringatan "source_ip belum diisi".
- Dashboard: `device_label_map` mengelompokkan per serial dasar ("HP 1 · SIM 1"); serial dasar juga dipetakan supaya tersamar
  di teks kejadian (`HP SERIAL terputus`). Penggantian teks mendahulukan kunci terpanjang.
- `fix-sinr --serial SERIAL` juga mengenai `SERIAL/sim1` dan `SERIAL/sim2`.
- Tes: `tests/test_dual_sim.py` (config, collector dengan fixture asli S22, probe, speedtest, selftest, uploader, fix-sinr,
  label dashboard).

Perlu uji manual:
- [ ] S22 dual-SIM (Telkomsel + Indosat) dengan dua entri: `devices`, `probe`, `selftest`, lalu `run` ≥ 1 jam; cek dua baris
      per pembacaan, diagnosis untuk kedua operator, dan rekomendasi operator di kos yang sama.
- [ ] Tethering lewat SIM data: hasil speedtest tercatat untuk operator slot yang benar; ganti SIM data di HP lalu pindahkan
      `source_ip`.
- [ ] Dashboard: label "HP 1 · SIM 1/2" dan teks kejadian tidak memuat serial asli.
- [ ] HP dual-SIM merek lain (mis. Infinix): SIM 2 terbaca sesuai `phone_id`.

## TODO / di luar cakupan

- HP dual-SIM dua slot sekaligus: hanya SIM data yang bisa diuji kecepatannya (tethering), jadi "Sel padat" untuk SIM lain
  selalu "tidak tersedia".
- `diagnose --rerun` membuat baris diagnosis ganda di Google Sheets (baris lama tidak dihapus dari sheet).
- Uploader "minimal sekali": batch bisa ganda di sheet kalau jawaban API hilang; belum ada dedup.
- Data Xiaomi asli di `data/ceksinyal_xiaomi.db` BELUM dikoreksi (verifikasi dilakukan pada salinan). Untuk memperbaikinya:
  `fix-sinr --db data/ceksinyal_xiaomi.db` (cek `--dry-run` dulu), lalu `diagnose --rerun --db ...`. Sama untuk Infinix:
  `fix-band --db data/ceksinyal_infinix.db`.

- Infinix SIM 2 (Tri): `rssnr=0` di `mSignalStrength` dan di semua CellInfo, kemungkinan nilai kosong, bukan 0 dB sungguhan.
  Parser masih menyimpannya sebagai SINR 0,0. Perlu dicek (bandingkan dengan aplikasi Network Cell Info) kalau SIM 2 ikut dipantau.
- Xiaomi Android 10 (Redmi 9C): `pci`/`cell_id` kosong di semua sampel, `earfcn`/`band` hanya ±21% sampel. Perlu sumber lain.
- Samsung Galaxy S22 (SM-S901E, Android 15/One UI 7, dual-SIM Telkomsel + Indosat): `mCi`/`mTac` disamarkan sebagian
  (`mCi=1******19`). Sebelumnya terbaca sebagai cell_id 1; sekarang None (regex `_key_re` menolak angka yang diikuti `*`),
  sehingga aturan handover memakai EARFCN. Fixture: `real_samsung_s22_android15_dualsim.txt`. Perlu driver USB Samsung di
  Windows dan Pemblokir Otomatis (Auto Blocker) dimatikan supaya USB debugging bisa dinyalakan. SINR NR (ssSinr) tidak dilaporkan.

---

# Dashboard web (Streamlit)

Status: tahap (a) lapisan data, (b) halaman, (c) privasi, (d) deploy + README **selesai dan ter-commit**. Mode sheets dan
deploy ke Streamlit Community Cloud hanya diuji dengan mock: **perlu uji manual**.

## Rencana dan struktur

| File | Isi |
|---|---|
| `ceksinyal/dashboard/data.py` | Lapisan data (pandas saja, tanpa streamlit): pemuat SQLite/Sheets, normalisasi skema, kategori, ringkasan, perbandingan, rekomendasi, kualitas data, alias privasi, konversi waktu |
| `ceksinyal/dashboard/settings.py` | Pengaturan: variabel lingkungan → `st.secrets` → `config.yaml`; pemuat sesuai mode |
| `ceksinyal/dashboard/charts.py` | Grafik Altair |
| `ceksinyal/dashboard/app.py` | Tujuh halaman (tab) + filter |
| `dashboard/streamlit_app.py`, `dashboard/requirements.txt` | Titik masuk (lokal dan Cloud) dan dependensi opsional |
| `.streamlit/secrets.toml.example` | Contoh secrets berisi placeholder (`secrets.toml` asli di-.gitignore) |
| `tests/test_dashboard_data.py`, `_settings.py`, `_app.py`, `dashboard_helpers.py` | Tes lapisan data, pengaturan + mode sheets (gspread palsu), smoke test AppTest, DB sintetis |

Skema DataFrame bersama (waktu = datetime UTC ber-zona):
- `measurements` (satu baris per menit per HP): ts, kos, device, operator, n_samples, n_no_service, n_parse_failed, rat,
  rsrp, rsrp_min, rsrq, sinr, pci, cell_id, earfcn, band
- `speedtests`: ts, kos, operator, method, ping_ms, download_mbps, upload_mbps, ok, error
- `diagnoses`: window_start, window_end, kos, operator, n_samples, median_rsrp, median_sinr, median_download,
  cell_changes, result, advice, detail
- `events`: ts, kos, operator, type, detail

Grafik: (1) linimasa RSRP/RSRQ/SINR per operator dengan latar periode bermasalah dan garis batas kategori;
(2) batang bertumpuk persen waktu Baik/Cukup/Buruk per kos × operator; (3) unduh, unggah, ping terhadap waktu.

Dependensi baru (opsional, hanya `dashboard/requirements.txt`): `streamlit`. `pandas` dan `altair` sudah ikut terpasang
bersama streamlit, jadi tidak ada pustaka grafik tambahan. `requirements.txt` inti tidak berubah.

## Keputusan desain (default tanpa bertanya)

- **Tab `events` ditambahkan ke uploader** (kejadian putus dibutuhkan dashboard): kolom baru `events.uploaded` lewat
  `db.migrate()`, tab `events` berisi signal_lost/diagnosis_changed/collector_error; `daily_summary` tidak dikirim.
  Kejadian lama di DB ikut terkirim pada upload berikutnya. Dashboard tetap jalan kalau tab `events` belum ada.
- **measurements disamakan ke per menit** di lapisan data dengan memanggil `uploader.sheets.aggregate_minutes` pada data
  SQLite. Ada tes yang membuktikan SQLite → uploader → Sheets palsu → `load_sheets` menghasilkan DataFrame identik dengan
  `load_sqlite`. Spreadsheet yang diisi per sampel (`aggregate_measurements: false`) juga diagregasi saat dimuat.
- Median di dashboard = median dari rata-rata per menit (bukan per sampel seperti `report`), jadi bisa sedikit beda.
- **Kategori**: Baik ≥ batas baik, Buruk < batas buruk, selain itu Cukup. Batas buruk RSRP/SINR = ambang diagnosis;
  batas lain di `dashboard.*` (RSRP baik −100, RSRQ −10/−15, SINR baik 10, unduh 10/2 Mbps). Batas baik tidak bisa lebih
  rendah dari batas buruk.
- **"24 jam terakhir" dihitung dari data terbaru**, bukan jam sekarang; data lama tetap tampil dengan peringatan
  "Alat ukur diam" kalau lebih tua dari `stale_minutes`.
- **Privasi**: mode publik bawaan `true` di mana pun (termasuk lokal; matikan dengan `--no-public` atau
  `dashboard.public: false`). Kos tanpa alias → "Kos N" menurut urutan abjad nama asli. Serial → "HP N" (urut kos,
  operator, serial) dan tidak pernah tampil di mode apa pun. Rincian `collector_error` diganti kalimat umum; IP lokal di
  pesan error speedtest disamarkan; `source_ip` tidak dimuat sama sekali. Pesan error pemuatan hanya menampilkan nama
  kelas exception.
- **Satu halaman dengan 7 tab** (bukan multi-halaman): tab bisa digeser di HP dan filter berlaku untuk semuanya.
- **Linimasa** dirender sebagai tiga grafik terpisah per operator (bukan satu grafik gabungan), karena grafik gabungan
  Vega-Lite tidak mengikuti lebar layar HP. Titik diringkas ke ≤ 600 per seri; jeda data memutus garis.
- **Latar periode bermasalah satu warna** + tabel periode di bawah grafik; jenis diagnosis tidak dibedakan lewat warna
  (7 warna status tidak terbedakan bagi buta warna). Kategori selalu ikon + teks.
- Cache `st.cache_data` dengan TTL `cache_ttl_seconds` (300); kunci cache tidak memuat rahasia; untuk SQLite, waktu ubah
  file ikut jadi kunci supaya data baru langsung terbaca.
- Titik masuk di `dashboard/streamlit_app.py` supaya `dashboard/requirements.txt` berada di folder yang sama (Cloud
  memakai file dependensi di folder file utama), dan `requirements.txt` inti tetap ramping.
- Baris ganda di Sheets (rerun diagnosis, batch terkirim dua kali) dibuang saat dimuat.

## Verifikasi dengan data asli (mode sqlite, salinan DB yang sudah dikoreksi fix-sinr / fix-band)

Semua 7 tab tampil tanpa exception untuk kedua DB (lewat AppTest; Xiaomi juga lewat server sungguhan + tangkapan layar;
lebar HP 390 px dicek dengan DB sintetis dua operator).

| | Xiaomi (`Garden House` → tampil "Kos 1") | Infinix (`belum-diatur` → tampil "Kos 1") |
|---|---|---|
| Baris per menit | 127 | 9 |
| Diagnosis terakhir | Normal (jendela sampai 15/11 17:50 WIB) | Normal (sampai 15/11 23:30 WIB) |
| Median RSRP | −91,5 dBm → Baik | −64,8 dBm → Baik |
| Median RSRQ | −12,8 dB → Cukup | −10,8 dB → Cukup |
| Median SINR | 3,9 dB → Cukup | 11,8 dB → Baik |
| Unduh terakhir | Tidak ada data | Tidak ada data |
| Terakhir terlihat | 15/11 17:49 WIB, peringatan "Alat ukur diam" | 15/11 23:24 WIB, peringatan "Alat ukur diam" |
| Waktu RSRP Baik/Cukup/Buruk | 100 / 0 / 0 % | 100 / 0 / 0 % |
| Waktu RSRQ Baik/Cukup/Buruk | 0,8 / 96,1 / 3,1 % | 0 / 100 / 0 % |
| Waktu SINR Baik/Cukup/Buruk | 0,8 / 92,1 / 7,1 % | 100 / 0 / 0 % |
| Jendela diagnosis | 13 Normal, 2 Data kurang; 0 periode bermasalah | 1 Normal, 1 Data kurang |
| Rekomendasi | belum bisa (hanya 1 operator) | belum bisa (hanya 1 operator) |
| Kejadian / speedtest | 0 / 0 | 0 / 0 |
| Kualitas data (HP 1) | RSRP/RSRQ/SINR 100%, PCI 0%, identitas sel 0%, EARFCN/band 22% menit; 1 jeda 15:35–15:49 WIB (14 menit) | semua kolom 100%, tanpa jeda |

Catatan pencocokan: laporan (`report`) memberi median per sampel −91 dBm / 4,5 dB untuk Xiaomi; dashboard memberi
−91,5 dBm / 3,9 dB karena memakai rata-rata per menit. EARFCN "22% menit" vs "21% sampel" dengan alasan yang sama.

## Perlu uji manual (dashboard)

- [ ] Mode sheets dengan spreadsheet asli: service account khusus baca (Viewer), `python -m ceksinyal dashboard --mode sheets`.
- [ ] Jalankan `upload` sekali setelah pembaruan ini: tab `events` terbentuk dan kejadian lama terkirim.
- [ ] Deploy ke Streamlit Community Cloud: main file `dashboard/streamlit_app.py`; pastikan Cloud memasang dari
      `dashboard/requirements.txt` (kalau tidak, salin isinya ke berkas dependensi yang diminta Cloud).
- [ ] Secrets di Cloud: `private_key` satu baris dengan `\n`; nama kos tampil sebagai alias; tidak ada serial/nama asli.
- [ ] Pengaturan Sharing di Cloud: cek apakah akun bisa membatasi penonton; putuskan publik atau terbatas.
- [ ] Buka di HP sungguhan (Android + iPhone): tab bisa digeser, panel filter terbuka, grafik bisa disentuh.
- [ ] Data ≥ 1 hari dari ≥ 2 kos dan ≥ 2 operator: cek kecepatan muat, rekomendasi, dan perbandingan antar-kos.
- [ ] Minta satu orang non-teknik membaca tab Ringkasan dan "Cara membaca": apakah kalimatnya dimengerti.
- [ ] Kuota baca Sheets saat banyak penonton (TTL 300 detik seharusnya cukup).

## Beranda level 1-5 untuk orang awam (2026-11-18, masukan dosen)

Masukan: dashboard lebih ramah orang awam, level 1-5 seperti bar sinyal HP di halaman utama, detail di menu lanjutan.

Keputusan desain:
- Tampilan awal "Beranda"; tab teknis lama pindah ke "Detail lebih lanjut" (`st.segmented_control`, key `tampilan`).
  Dipilih daripada `st.navigation` karena hanya dua tampilan, tetap native, mudah disentuh di HP, dan bisa dites AppTest.
- Level dihitung di `data.quality_level` (pandas saja, tanpa streamlit): median RSRP dan SINR dari
  `dashboard.level_window_minutes` terakhir + uji kecepatan berhasil terakhir <= 30 menit; level = minimum ("mata rantai
  terlemah"). Batas level diturunkan dari `Categories` (`level_cuts`), tidak di-hardcode: level 3 = batas Buruk, level 4 =
  batas Baik, level 2/5 = satu langkah (selisih baik-buruk; unduh: setengah/dua kali) di luar batas itu.
- Bar = 5 karakter Markdown berwarna (▂▃▅▆█) lewat `st.header`; selalu disertai ikon + teks + "N dari 5" (bukan warna saja).
- Kalimat "cocok untuk" dan "penyebab utama" (besaran yang membatasi) dalam bahasa awam; tanpa istilah RSRP/SINR di Beranda.
- Kos dengan dua operator: "Paling bagus di sini" dari `recommendations` (aturan diagnosis yang sama).

Perlu uji manual:
- [ ] Tunjukkan Beranda ke dosen dan ke 1-2 orang non-teknik: apakah level dan kalimatnya langsung dimengerti.
- [ ] Buka di HP (Android + iPhone): kartu bertumpuk rapi, bar terbaca di tema terang dan gelap.
- [ ] Bandingkan level dengan pengalaman nyata (buka YouTube/video call) di beberapa titik untuk kalibrasi batas.

## Perbaikan filter dashboard (2026-11-27)

Masalah: (1) "Rentang waktu" dihitung dari data terbaru seluruh dataset, jadi kos yang alat ukurnya sudah berhenti
hilang di "24 jam terakhir"; (2) filter Kos/Operator menyimpan pilihan lama di session_state, sehingga kos/operator
baru setelah "Muat ulang data" tidak ikut terpilih.

Keputusan desain:
- `Dataset.recent_per_kos(hours)` (data.py, fungsi murni): patokan tiap kos = pengukuran terakhirnya di measurements;
  dipakai untuk measurements, speedtests, diagnoses (`window_end`), dan events. Kos yang hanya ada di tabel lain
  memakai waktu terakhirnya di tabel itu; baris tanpa kos memakai data terbaru seluruh dataset. `None` = semua data.
- Patokan dihitung dari data sebelum filter operator (per kos, sesuai permintaan), lalu filter kos/operator diterapkan.
- `Dataset.filter(kos=...)` kini juga meloloskan baris tanpa kos (seperti baris tanpa operator), supaya kejadian umum
  tidak hilang. Saat ini `_frame` masih membuang baris tanpa kos, jadi tidak ada perubahan tampilan.
- `_multiselect_all` (app.py): daftar opsi terakhir disimpan di `filter_kos__opsi`/`filter_operator__opsi`; kalau
  berubah, pilihan direset ke semua; kalau sama, pilihan pengguna dipertahankan dan nilai basi dibuang. Widget tidak
  lagi memakai `default=` (nilai lewat session_state saja, menghindari peringatan Streamlit).

Perlu uji manual:
- [ ] Di Streamlit Cloud: kos yang sudah berhenti mengukur tetap tampil di "24 jam terakhir" dengan data terakhirnya.
- [ ] Tambah kos baru (atau ganti alias di secrets), klik "Muat ulang data": kos baru langsung terpilih tanpa refresh browser.

## Perbaikan tampilan dashboard (2026-12-09)

Masalah dari data asli: Beranda menulis "Cukup 3/5, penyebab utama: Sinyal terganggu oleh sinyal lain" untuk Tri di
Kosmo, padahal Perbandingan menunjukkan 100% jendela Normal; rekomendasi "Telkomsel paling jarang bermasalah" muncul
walau Telkomsel dan Tri sama-sama 100% Normal.

Keputusan desain:
- Kalimat penyebab level 3 (rentang Cukup) dipisah dari level 1-2 (`LEVEL_CAUSES_FAIR` vs `LEVEL_CAUSES`). Level 3
  tidak menyebut interferensi/lemah/lambat sebagai masalah, karena diagnosis baru menyebutnya kalau nilainya di bawah
  batas Buruk. Kalimat memuat nilai besaran pembatas (`Level.values`, format `data.fmt_num`: koma desimal, "−").
- Beranda kini menampilkan angka di kalimat penyebab (dBm, SINR ... dB, Mbps); singkatan RSRP/RSRQ tetap tidak muncul.
- `Recommendation.tied`/`tie`/`normal_share`/`rsrp`: kalau porsi Normal sama, teks Beranda menyebut semua operator yang
  seri dan bahwa pemenang hanya unggul di kekuatan sinyal (atau "setara" kalau RSRP sama setelah dibulatkan).
- `.streamlit/config.toml`: aksen `#1f6feb` (kontras 4,6:1 di latar terang/teks putih, 4,1:1 di latar gelap) untuk
  `[theme]`, `[theme.light]`, `[theme.dark]` supaya pilihan tema terang/gelap tetap ada. File ini di-commit;
  `secrets.toml` tetap di-.gitignore.
- Beranda: `st.columns(3)` tetap (lebar kartu sama berapa pun operatornya; di layar <= 640 px menumpuk), ringkasan
  "5–4 baik · 3 cukup · 2–1 buruk · 0 tidak ada sinyal" di atas kartu, keterangan ET4132 pindah ke bawah sidebar.
- Linimasa: sumbu waktu selalu dd/mm HH:MM; label kecil "Baik"/"Buruk" di ujung kanan garis batas (bukan arsiran).
- Kecepatan: seri < 5 uji hanya titik (`charts.MIN_POINTS_FOR_LINE`); besaran yang tiap serinya baru 1 uji tampil
  sebagai `st.metric` + waktu uji, bukan grafik satu titik.

Perlu uji manual:
- [ ] Buka di HP asli (~390 px): kartu Beranda menumpuk satu kolom, kepala halaman tidak lagi makan setengah layar.
  (Di sesi ini jendela Chrome tidak bisa dikecilkan di bawah lebar desktop, jadi tampilan HP belum dicek.)
- [ ] Tema terang dan gelap: chip filter, tab aktif, dan tombol terpilih biru dan terbaca.
- [ ] Data asli Kosmo: Tri level 3 kini menulis "Sinyal kurang bersih (SINR … dB), tetapi belum tergolong
  interferensi."; rekomendasi menulis "Telkomsel dan Tri sama-sama jarang bermasalah; …".

## TODO / keterbatasan dashboard

- Diperbaiki: spreadsheet ber-locale Indonesia (`in_ID`) mengembalikan angka berformat "25,68" sehingga grafik
  kecepatan kosong di mode sheets. Pembaca kini memakai `UNFORMATTED_VALUE`; teks berkoma desimal juga diterima.
- Di laptop ini Windows Application Control memblokir DLL pandas 3.1.1 dan pyarrow 26; tes dijalankan dengan
  pandas 2.2.3 + pyarrow 18.1.0. Kode ditulis untuk pandas 2 dan 3, tetapi pandas 3 belum pernah dijalankan di sini.
- Alias otomatis "Kos N" bisa bergeser kalau kos baru ditambahkan; daftarkan alias secara eksplisit.
- Seluruh isi tab Sheets dibaca tiap muat ulang; untuk data berbulan-bulan perlu pembatasan rentang di sisi pemuat.
- Warna grafik memakai palet mode terang; di tema gelap masih terbaca tetapi belum disetel khusus.
- Tabel lebar (perbandingan, kualitas data) digeser menyamping di HP.
