# Kubus Indonesia: ERA5 harian 1991–2024

Dibuat 17 Desember 2026 dini hari (WIB). Skrip: `scripts/bangun_kubus.py` (bangun) dan `scripts/cek_kubus.py` (cek + agregat bulanan). File data **tidak ada di repo** (~780 MB); lihat [`../data/README.md`](../data/README.md).

## Kenapa bikin kubus?

Di pilot, tiap soal menarik data jam-an langsung dari ARCO-ERA5. Masalahnya, satu potongan ARCO = **1 jam seluruh bumi**. Untuk satu titik di Bogor selama sebulan pun, kita tetap menarik 744 peta dunia. Untuk 150 soal plus normal 30 tahun, itu boros dan lambat, dan tiap soal bisa beda cara menghitung.

Jadi kebalikannya: tarik **sekali** semua data yang mungkin terpakai (wilayah Indonesia, 34 tahun), ringkas jadi harian, simpan. Setelah itu semua jawaban benar dihitung dari kubus yang sama dengan aturan yang sama. Ini prinsip penting di benchmark: **satu sumber kebenaran, satu definisi**.

## Isi kubus

| File (di `data/kubus/`) | Isi | Ukuran |
|---|---|---|
| `era5_indonesia_harian_YYYY.nc` (34 file, 1991–2024) | `t2m_mean`, `t2m_min`, `t2m_max` (°C), `tp` (mm/hari), dimensi `time` × `latitude` (69) × `longitude` (185) | ~23 MB per tahun, 734 MB total |
| `era5_indonesia_statis.nc` | `lsm` (fraksi darat 0–1), `elevasi` (m, geopotensial permukaan / g) | 0,1 MB |
| `era5_indonesia_bulanan_1991_2024.nc` | agregat bulanan: rata-rata `t2m_mean/min/max`, total `tp`, `n_hari` | 44 MB |

Hasil cek (`results/kubus/cek_kubus.json`) dan log waktu bangun (`results/kubus/log_bangun.txt`) ada di repo.

## Keputusan desain (dan alasannya)

1. **Hari = hari kalender WIB (UTC+7).** ERA5 memakai UTC. Kalau hari dihitung UTC, "hujan tanggal 25" sebenarnya jam 07.00 tanggal 25 s/d 07.00 tanggal 26 WIB. Orang Indonesia bertanya dengan jam WIB, jadi kubus memakai WIB, sama dengan pilot.
   - Suhu (nilai sesaat per jam): hari D = jam 17 UTC (D−1) s/d 16 UTC D, 24 nilai.
   - Hujan: nilai jam t = akumulasi 1 jam yang **berakhir** di t. Jadi hari D = nilai jam 18 UTC (D−1) s/d 17 UTC D. Detail kecil yang gampang meleset satu jam.
   - Catatan: untuk wilayah WITA/WIT (Sulawesi, Maluku, Papua) hari WIB bergeser 1–2 jam dari hari lokal. Untuk total bulanan efeknya kecil; untuk soal harian di Indonesia timur, hal ini perlu disebut di soal.
2. **Kotak 6° LU – 11° LS, 95° – 141° BT.** Mencakup Sabang sampai Merauke dan Rote. Laut ikut tersimpan (bisa disaring dengan `lsm`).
3. **Min/maks dari 24 nilai jam-an**, bukan dari variabel ERA5 `mx2t`/`mn2t`. Alasannya: separuh waktu baca, dan cara ini sama dengan "daily statistics" yang umum dipakai. Konsekuensinya: maks sedikit lebih rendah (dan min sedikit lebih tinggi) daripada ekstrem sebenarnya di antara jam.
4. **NetCDF per tahun**, float32, zlib, dengan kuantisasi `least_significant_digit=2` (presisi ~0,008 °C / mm). Per tahun supaya bisa dilanjut kalau terputus dan mudah dibuka satu-satu. Kuantisasi membuat file ~3× lebih kecil tanpa memengaruhi toleransi soal (±0,3 °C, ±5%).
5. **Normal = 1991–2020** (standar WMO), dan kubus sampai 2024 supaya ada tahun "baru" untuk soal anomali.

## Trik baca

Tiap potongan ARCO dikompres blosc-lz4 dalam **8 blok @ 512 KB**, disusun baris per baris dari kutub utara ke selatan. Baris lintang Indonesia hanya ada di blok ke-4 dan ke-5. Header blosc menyimpan posisi tiap blok. Jadi skrip:

1. mengambil header (~300 byte) lewat HTTP range,
2. mengambil hanya 2 blok itu (~0,6 MB, bukan 2,3 MB),
3. mendekompresi sendiri (lz4 + membalik byte-shuffle).

Hasilnya ~2× lebih cepat dan 4× lebih hemat jaringan. Supaya tidak asal percaya, tiap tahun skrip membandingkan 3 jam hasil trik ini dengan dekompresi penuh; semuanya identik bit per bit. Kalau format potongan berbeda, skrip otomatis kembali ke cara aman.

Waktu bangun: ~22 menit untuk 34 tahun (3 proses paralel, ~110 detik per tahun) dari mesin cloud. Total data yang ditarik tetap ~350 GB. **Jangan bangun ulang lewat koneksi rumahan** kecuali siap menunggu berjam-jam; coba satu tahun dulu.

## Hasil cek (semua lulus)

| Cek | Hasil |
|---|---|
| 1. Kelengkapan | 12.419 hari dari 12.419 seharusnya, 0 hari hilang, 0 dobel, 0 NaN |
| 2. Satuan & rentang | Suhu harian 1,9 – 40,7 °C (masuk akal setelah K→°C), hujan ≥ 0 mm, min ≤ rata-rata ≤ maks di semua sel dan hari. Hujan harian terbesar 549 mm (8 Mei 2020, pojok laut 6° LU 95° BT; sel sekitarnya juga 380–410 mm, jadi sistem badai, bukan angka nyasar) |
| 3. Cocok dengan pilot | Persis: Bogor Jan 2020 25,35 °C; Jabodetabek 481,1 mm; 5 kota sama (Jakarta 457,1 vs 457,0, beda pembulatan); anomali +0,57 / normal 24,78; Jakarta 1 hari ≥ 50 mm (25 Jan, 100,7 mm). 30 nilai Januari Bogor 1991–2020 sama semua dengan pilot |
| 4. Pola musim | Jawa darat: terbasah Jan (385 mm), terkering Agu (46 mm), pola monsun. Ambon: puncak Mei–Jun, kering Sep–Nov, pola lokal Maluku yang terbalik dari Jawa. Pontianak: dua puncak (Apr dan Nov), pola ekuatorial |
| 5. Suhu vs ketinggian | Turun 5,2 °C per km (wajar; laju penurunan lingkungan ~5–6,5 °C/km). Sel tertinggi (Pegunungan Jayawijaya, elevasi sel 3.150 m) rata-rata 11,2 °C. Bandung 21,5 °C vs Jakarta 27,0 °C |
| Bonus: tren | Suhu rata-rata darat Indonesia naik ~0,31 °C per dekade (24,6 °C tahun 1991 → 26,0 °C tahun 2024). Ini angka ERA5, belum dibandingkan dengan BMKG |

Cek 3 adalah cek paling kuat, karena pilot menghitung dari data jam-an dengan kode terpisah. Dua jalur berbeda yang hasilnya sama berarti definisi hari dan satuannya konsisten.

## Keterbatasan

- **Ini "menurut ERA5", bukan kenyataan.** Sel ~28 km. Hujan ekstrem lokal teredam (banjir 1 Jan 2020: BMKG Halim 377 mm vs sel ERA5 53 mm). Pola Ambon benar bentuknya, tetapi selnya hanya 18% darat.
- Min/maks dari nilai jam-an (lihat keputusan 3).
- Hari WIB dipakai juga untuk WITA/WIT.
- Hanya suhu dan hujan. Kelembapan, angin, radiasi belum ada; kalau soal membutuhkan, variabel bisa ditambah ke skrip yang sama (waktu baca naik ~11 menit per variabel).
- ERA5 bukan data stasiun, jadi kubus ini belum bisa menjawab "berapa menurut BMKG".

## Cara pakai

```python
import xarray as xr
ds = xr.open_mfdataset("data/kubus/era5_indonesia_harian_*.nc")   # butuh dask; atau buka per tahun dengan open_dataset
st = xr.open_dataset("data/kubus/era5_indonesia_statis.nc")
# suhu Bogor Jan 2020 (sel terdekat -6.5, 106.75)
print(float(ds.t2m_mean.sel(time="2020-01", latitude=-6.5, longitude=106.75).mean()))   # 25.35
# hujan harian Jakarta 25 Jan 2020
print(float(ds.tp.sel(time="2020-01-25", latitude=-6.25, longitude=106.75)))          # 100.7
```

Catatan: `latitude` urut dari utara ke selatan, jadi potong dengan `slice(-6.0, -6.75)`, bukan `slice(-6.75, -6.0)`.

## Langkah berikutnya

1. **Daftar 40 lokasi + 8 wilayah.** Tiap lokasi ditetapkan selnya (lat/lon sel, fraksi darat, elevasi) dari `era5_indonesia_statis.nc`, supaya soal tidak ambigu. Hindari sel yang daratnya < 50% kecuali disengaja (kota pesisir).
2. **Generator soal.** Template per jenis (nilai bulanan, rata-rata wilayah, peringkat, anomali, tren, kejadian harian, tidak bisa dijawab) × lokasi × periode, jawaban benar langsung dari kubus. Soal ditulis dan dibekukan dulu, baru dijawab model lain di sesi bersih.
3. Cek silang sebagian jawaban dengan Open-Meteo dari laptop.
