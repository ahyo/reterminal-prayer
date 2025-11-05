# Aplikasi Jadwal Sholat untuk reTerminal

Aplikasi ini menampilkan jadwal sholat harian pada Seeed reTerminal (Raspberry Pi CM4) lengkap dengan alarm otomatis dan integrasi awal ke ekosistem IoT (MQTT). Sistem dibangun dengan Python dan antarmuka PySide6 sehingga dapat dijalankan langsung pada layar sentuh reTerminal.

## Fitur Utama
- Perhitungan jadwal sholat lokal (Fajr, Dhuhr, Asr, Maghrib, Isha) menggunakan algoritma PrayTimes.
- Alarm otomatis dengan opsi audio file (format `.wav`) atau fallback beep.
- Countdown dan informasi jadwal berikutnya pada UI.
- Integrasi MQTT opsional untuk mengirim event ke perangkat IoT lain (lampu, relay, dsb).
- Mode headless untuk dijalankan tanpa antarmuka grafis.

## Persiapan Lingkungan
1. Pastikan Python 3.11 atau lebih baru terpasang pada reTerminal / Raspberry Pi OS.
2. Install ketergantungan sistem untuk PySide6 (biasanya sudah tersedia pada Raspberry Pi OS, namun jika perlu: `sudo apt install python3-pyside6 qt6-base-dev`).
3. Install dependency Python:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. (Opsional) Siapkan file audio adzan format `.wav` di folder `assets/adhan.wav`.

## Konfigurasi
Pengaturan aplikasi berada di `config/app_config.toml`. Parameter penting:

- `location.latitude`, `location.longitude`, `location.timezone`: sesuaikan dengan lokasi Anda.
- `calculation.method`: metode perhitungan (`MWL`, `ISNA`, `Egypt`, `Makkah`, dsb).
- `alarms.prayers`: daftar sholat yang ingin diaktifkan alarmnya.
- `alarms.audio_file`: path ke file `.wav` untuk alarm.
- `iot.enabled`: nyalakan (`true`) untuk mengaktifkan MQTT, kemudian isi `host`, `port`, `topic`, `username`, `password` sesuai broker Anda.

## Cara Menjalankan
### Mode GUI (default)
```bash
python -m app.main
```

### Mode Headless
```bash
python -m app.main --headless
```

Gunakan `--config /path/ke/config.toml` jika ingin memakai file konfigurasi lain.

## Integrasi IoT (MQTT)
Saat IoT diaktifkan, aplikasi akan mem-publish payload JSON sederhana:

```json
{
  "event": "Maghrib",
  "time": "2024-01-01T18:03:00+07:00"
}
```

Topik ditentukan oleh `iot.topic`. Token `{event}` akan digantikan dengan nama event dalam huruf kecil (misal `reterminal/prayer/maghrib`). Anda dapat meng-subscribe topik ini untuk mengendalikan perangkat tambahan seperti lampu, relay, ataupun sistem otomatis lain.

## Struktur Proyek
```
app/
├── alarm.py          # Manajemen alarm audio
├── config.py         # Loader konfigurasi
├── engine.py         # Orchestrator jadwal, alarm, IoT
├── main.py           # Entry point CLI/GUI
├── prayer_calculator.py  # Algoritma perhitungan jadwal
├── scheduler.py      # Scheduler event threaded
└── ui/
    └── main_window.py
config/
└── app_config.toml   # Pengaturan default
assets/
└── adhan.wav         # (Opsional) file audio
```

## Pengembangan Selanjutnya
- Tambah widget kontrol IoT langsung dari UI.
- Rekam log historis alarm dan notifikasi.
- Sinkronisasi otomatis lokasi (GPS / API) serta metode hisab lokal.
