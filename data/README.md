# data/

Folder ini untuk data besar yang **tidak di-commit** (sudah diabaikan oleh `.gitignore`):

| Folder | Isi | Ukuran | Cara membuat |
|---|---|---|---|
| `data/kubus/` | Kubus ERA5 harian Indonesia 1991–2024 (34 file), file statis (fraksi darat, elevasi), dan agregat bulanan | ~780 MB | `python scripts/bangun_kubus.py` lalu `python scripts/cek_kubus.py` |
| `data/cache/` | Potongan NetCDF kecil untuk soal pilot | beberapa MB | otomatis dari `python scripts/ground_truth.py` |

Membangun kubus lengkap menarik ~350 GB dari ARCO-ERA5 (~22 menit dari mesin cloud, bisa berjam-jam dari koneksi rumahan). Coba satu tahun dulu:

```bash
python scripts/bangun_kubus.py 2020 2020
```

Data ini turunan ERA5 (Copernicus Climate Change Service). Kalau dibagikan ulang, sertakan atribusi: *Contains modified Copernicus Climate Change Service information [tahun]*, dan sitasi ERA5 (lihat README utama).
