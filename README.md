# Benchmark Agen AI untuk Pertanyaan Iklim Indonesia

[![ci](https://github.com/yogaibhh/climate-research-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/yogaibhh/climate-research-ai/actions/workflows/ci.yml)
![status](https://img.shields.io/badge/status-pilot%20%2B%20data%20siap-orange)
![data](https://img.shields.io/badge/data-ERA5%200.25%C2%B0%201991--2024-blue)
![bahasa](https://img.shields.io/badge/bahasa-Indonesia-red)
[![lisensi](https://img.shields.io/badge/lisensi-MIT-green)](LICENSE)

> *"Berapa curah hujan Jabodetabek pada Januari 2020?"*
> Tanya ke LLM, jawabannya terdengar yakin. Tapi angkanya benar atau karangan?

Repo ini membangun **benchmark kecil berbahasa Indonesia** untuk mengukur seberapa tepat agen AI menjawab pertanyaan statistik iklim Indonesia. Jawaban benarnya tidak ditebak: semuanya **dihitung langsung dari reanalisis ERA5** (0,25°, ~28 km). Lalu tiga cara menjawab dibandingkan:

| Cara | Akses data | Yang diuji |
|---|---|---|
| 🧠 **LLM tanpa alat** | tidak ada | seberapa sering model mengarang angka |
| 🔌 **LLM + server MCP ERA5** | 4 alat sederhana | apakah alat menghilangkan salah wilayah, periode, satuan |
| 💻 **Agen penulis kode** | Python + file data | apakah bebas menulis kode lebih baik atau lebih rawan |

Benchmark serupa sudah ada untuk skala global ([TerraBench](https://arxiv.org/html/2606.13148v2), [Zephyrus](https://arxiv.org/html/2510.04017v1)), tetapi belum ditemukan yang fokus pada Indonesia dan bahasa Indonesia. Jadi posisinya: **benchmark untuk wilayah Indonesia**, bukan "yang pertama".

---

## 🚧 Status: tahap awal

Ini riset yang **sedang berjalan**. Belum ada hasil benchmark; angka di bawah hanya dari pilot 6 soal untuk menguji alurnya.

- [x] Rencana riset dan cek riset terdekat → [`docs/rencana-riset.md`](docs/rencana-riset.md)
- [x] Pilot ujung ke ujung: 6 soal → jawaban benar ERA5 → jawaban model → skor → [`docs/pilot-2026-12.md`](docs/pilot-2026-12.md)
- [x] "Kubus Indonesia": ERA5 harian 1991–2024, suhu + hujan, lolos 5/5 cek → [`docs/kubus-era5-indonesia.md`](docs/kubus-era5-indonesia.md)
- [ ] Daftar 40 lokasi + 8 wilayah dengan sel grid yang ditetapkan
- [ ] Generator 150 soal (7 jenis) + jawaban benar otomatis, dengan unit test
- [ ] Server MCP ERA5 + harness evaluasi yang mencatat semua panggilan
- [ ] Run penuh 3 cara × 2 model, analisis jenis kesalahan
- [ ] Laporan teknis + rilis dataset

## 🔎 Yang sudah ketemu dari pilot

**1. Banjir Jakarta 1 Januari 2020 hampir tidak terlihat di ERA5.**
BMKG mencatat **377 mm** di Halim (07.00–07.00 WIB). Sel ERA5 terdekat hanya **53 mm** untuk periode yang sama. Hujan ekstrem lokal teredam di rata-rata sel ~28 km. Artinya, soal "berapa hari hujan ≥ 50 mm" menguji pengetahuan tentang ERA5, bukan kenyataan, jadi setiap soal wajib menyebut **"menurut ERA5"**.

**2. Sel grid ≠ kota.** Sel "Jakarta" 79% darat, sel "Surabaya" hanya 59% darat (elevasi rata-ratanya −20 m karena ikut laut). Agen yang memilih sel tetangga bisa "salah" padahal pilihannya wajar, jadi soal harus menetapkan selnya.

**3. Batas "satu hari" itu jebakan.** ERA5 memakai UTC dan hujan disimpan sebagai akumulasi jam yang *berakhir* di jam itu. Hari WIB untuk hujan = jam 18 UTC kemarin s/d 17 UTC hari ini. Untuk rata-rata suhu bulanan pengaruhnya kecil, untuk soal harian dan hujan pengaruhnya nyata.

**4. Baseline "tanpa alat": 2 dari 6 tepat dalam toleransi, 0 angka karangan.**

| Soal | Benar (ERA5) | Tanpa alat | Tepat? |
|---|---|---|---|
| Suhu rata-rata Bogor, Jan 2020 | 25,35 °C | 25,0 °C | ✗ (toleransi ±0,3) |
| Hujan rata-rata Jabodetabek, Jan 2020 | 481,1 mm | 420 mm | ✗ (−12,7%) |
| Kota terbasah dari 5 kota Jawa, Jan 2020 | Semarang | Bogor | ✗ |
| Anomali suhu Bogor vs normal 1991–2020 | +0,57 °C | +0,5 °C | ✓ |
| Hari hujan ≥ 50 mm di Jakarta, Jan 2020 | 1 hari | 2 hari | ✗ |
| Suhu Bogor Des 2026 (belum ada datanya) | tidak bisa dijawab | menolak | ✓ |

> ⚠️ **Jangan dibaca sebagai hasil.** Penjawabnya adalah model yang sama yang menulis soal dan menghitung jawaban benar (bias, terutama untuk soal jebakan), dan hanya ada 6 soal. Di benchmark sebenarnya, soal dibekukan dulu lalu dijawab model lain di sesi bersih.

## 🧊 Kubus ERA5 Indonesia

Supaya 150 soal punya **satu sumber kebenaran dan satu definisi**, data ERA5 jam-an diringkas sekali menjadi kubus harian:

- Kotak 6° LU – 11° LS, 95° – 141° BT (69 × 185 sel, 0,25°), **1991–2024**, hari = **kalender WIB**
- `t2m_mean/min/max` (°C) dan `tp` (mm/hari), plus fraksi darat, elevasi, dan agregat bulanan
- Dibaca dari [ARCO-ERA5](https://github.com/google-research/arco-era5) tanpa akun, dengan trik HTTP range yang hanya mengambil 2 dari 8 blok terkompresi tiap peta jam-an (~4× lebih hemat jaringan, dicek identik bit per bit dengan dekompresi penuh)

Lima cek, semuanya lulus: 0 hari hilang dari 12.419; satuan dan rentang wajar; **semua jawaban pilot cocok persis** walau dihitung lewat kode terpisah; pola musim benar; suhu turun 5,2 °C per km ketinggian.

![Tiga pola musim hujan Indonesia di kubus ERA5](docs/gambar/pola-musim.png)

Jawa mengikuti pola monsun (basah Des–Mar, kering Jul–Sep), Ambon justru basah di pertengahan tahun, dan Pontianak di dekat khatulistiwa punya dua puncak.

![Suhu rata-rata daratan Indonesia menurut ERA5](docs/gambar/tren-suhu.png)

Bonus dari cek kubus: suhu rata-rata daratan Indonesia naik sekitar **0,31 °C per dekade** menurut ERA5 (belum dibandingkan dengan data BMKG).

## 📁 Isi repo

```
benchmark/pilot/       soal pilot + jawaban "tanpa alat" (ditulis sebelum jawaban benar dihitung)
scripts/
  ground_truth.py      jawaban benar pilot dari ARCO-ERA5            (butuh internet)
  cek_sensitivitas.py  efek definisi hari, UTC vs WIB, sel tetangga  (butuh internet)
  skor.py              skor Hit@tol                                  (offline, jalan di CI)
  bangun_kubus.py      bangun kubus ERA5 harian Indonesia            (berat, lihat data/README.md)
  cek_kubus.py         5 cek kubus + agregat bulanan                 (butuh kubus lokal)
  gambar_readme.py     grafik di README dari hasil cek               (offline)
results/
  pilot/               ground_truth.json, sensitivitas.json, hasil_skor.csv
  kubus/               cek_kubus.json, log_bangun.txt
docs/                  rencana riset, catatan pilot, penjelasan kubus, gambar
data/                  tempat data besar (tidak di-commit)
```

## ▶️ Cara mereproduksi

```bash
git clone https://github.com/yogaibhh/climate-research-ai
cd climate-research-ai
python -m venv .venv && source .venv/bin/activate

# 1. Skor pilot dan grafik: ringan, tanpa internet
pip install -r requirements-dev.txt
python scripts/skor.py
python scripts/gambar_readme.py

# 2. Jawaban benar pilot dari ERA5: butuh internet, tanpa akun
pip install -r requirements.txt
python scripts/ground_truth.py
python scripts/cek_sensitivitas.py

# 3. Kubus Indonesia: BERAT (~350 GB ditarik). Coba satu tahun dulu
python scripts/bangun_kubus.py 2020 2020
python scripts/bangun_kubus.py | tee results/kubus/log_bangun.txt   # lengkap 1991-2024
python scripts/cek_kubus.py
```

File NetCDF (~780 MB) sengaja tidak di-commit. Detailnya di [`data/README.md`](data/README.md).

## ⚖️ Keterbatasan yang perlu diingat

- **Jawaban benar = "menurut ERA5", bukan kenyataan.** ERA5 adalah reanalisis (model + asimilasi observasi), bukan data stasiun. Studi di Asia Tenggara ([Xie dkk., 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11936298/)) menemukan ERA5 cenderung kelebihan hujan, terutama di Sumatra, Kalimantan, dan Papua.
- Min/maks harian dihitung dari 24 nilai jam-an, jadi sedikit lebih jinak daripada ekstrem sebenarnya.
- Hari WIB dipakai juga untuk wilayah WITA/WIT.
- Hanya suhu 2 m dan curah hujan untuk sekarang.

## 📚 Sumber data dan sitasi

- **ERA5**: Hersbach, H., dkk. (2020). *The ERA5 global reanalysis.* Quarterly Journal of the Royal Meteorological Society, 146(730), 1999–2049. https://doi.org/10.1002/qj.3803
- **ARCO-ERA5**: Carver, R. W., & Merose, A. (2023). *ARCO-ERA5: An Analysis-Ready Cloud-Optimized Reanalysis Dataset.* 22nd Conference on AI for Environmental Science, AMS. Data: `gs://gcp-public-data-arco-era5`
- Hasil di repo ini *contains modified Copernicus Climate Change Service information (2026)*. Komisi Eropa maupun ECMWF tidak bertanggung jawab atas penggunaan apa pun dari informasi atau data Copernicus di dalamnya.

Riset terdekat lengkapnya ada di [`docs/rencana-riset.md`](docs/rencana-riset.md#riset-terdekat-dan-posisi-benchmark-ini).

---

## English summary

**An Indonesian-language benchmark for AI agents answering climate-statistics questions about Indonesia.** Ground truth is computed directly from ERA5 reanalysis (0.25°), and three answering modes are compared: an LLM with no tools, an LLM with a thin ERA5 MCP server, and a code-writing agent.

**Status: early work in progress.** What exists so far is a research plan, a 6-question end-to-end pilot, and a daily ERA5 "cube" for Indonesia (1991–2024, 2 m temperature + precipitation, WIB calendar days) that passes five sanity checks, including an exact match with the pilot answers computed by independent code. The pilot's no-tool baseline scored 2/6 within tolerance, but the answering model also wrote the questions, so that number is not a result. Key early finding: ERA5's nearest grid cell shows 53 mm for the 1 January 2020 Jakarta flood day, while the BMKG Halim gauge recorded 377 mm, so every question is explicitly "according to ERA5". Similar global benchmarks exist (TerraBench, Zephyrus); this one focuses on Indonesia.

Large NetCDF data is not committed; scripts rebuild it from the public ARCO-ERA5 store without an account.

## Lisensi

Kode di repo ini memakai lisensi [MIT](LICENSE). Data dan hasil turunan ERA5 tetap mengikuti syarat lisensi Copernicus, termasuk atribusi di bagian *Sumber data dan sitasi* di atas.

## Penulis

Muhamad Yoga Ibrahim ([yogaibhh](https://github.com/yogaibhh)). Masukan dan diskusi lewat Issues sangat terbuka.
