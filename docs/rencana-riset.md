# Rencana riset: benchmark agen AI untuk pertanyaan iklim Indonesia

Disusun 14 Desember 2026. Rencana 10 minggu, ditambah 2 minggu cadangan, untuk membuat benchmark kecil berisi sekitar 150 pertanyaan iklim Indonesia dalam bahasa Indonesia. Jawaban benarnya dihitung langsung dari ERA5, lalu tiga cara menjawab dibandingkan: LLM tanpa alat, LLM dengan server MCP ERA5, dan agen yang menulis kode sendiri. Asumsi waktu: 6–8 jam per minggu, malam hari dan akhir pekan.

## Pertanyaan riset

1. Seberapa akurat LLM tanpa alat menjawab pertanyaan statistik iklim Indonesia, dan seberapa sering ia mengarang angka?
2. Seberapa besar akses ke ERA5 (lewat MCP atau lewat kode) mengurangi kesalahan, dan kesalahan apa yang tetap tersisa: wilayah, periode, atau satuan?
3. Opsional: apakah pertanyaan berbahasa Indonesia dengan nama tempat lokal lebih sulit daripada versi bahasa Inggrisnya?

Kontribusinya: benchmark terbuka, harness evaluasi yang bisa diulang orang lain, dan daftar jenis kesalahan agen pada data iklim tropis.

## Riset terdekat dan posisi benchmark ini

Sudah ada beberapa benchmark agen untuk data cuaca dan iklim, tetapi yang ditemukan bersifat global atau fokus di wilayah lain. Belum ditemukan yang fokus pada Indonesia atau bahasa Indonesia. Jadi klaim yang aman adalah **"benchmark kecil untuk wilayah Indonesia"**, bukan "yang pertama".

| Karya | Isinya | Bedanya dengan rencana ini |
|---|---|---|
| [TerraBench](https://arxiv.org/html/2606.13148v2) (MBZUAI, 2026) | 403 tugas lintas data ERA5, CMIP6, Sentinel-2 dan lainnya, 77 alat. Lebih dari 84% jawaban angka semua model di luar toleransi, terutama karena salah argumen dan salah angka, bukan salah pilih alat. | Sangat luas dan berbahasa Inggris. Rencana ini sempit: satu wilayah, statistik sederhana, dan memisahkan efek akses alat. |
| [Zephyrus](https://arxiv.org/html/2510.04017v1) (UC San Diego, Okt 2025) | Sekitar 2.100 soal, 46 jenis tugas, ERA5 dari WeatherBench 2 beresolusi 1,5°. Agen mengungguli model tanpa data sampai 35 poin, tetapi tugas sulit setara baseline. | Fokus global dan Amerika Serikat. Resolusi 1,5° terlalu kasar untuk pulau-pulau Indonesia; rencana ini memakai 0,25°. |
| [Climate Knowledge in LLMs](https://arxiv.org/abs/2510.08043) (AWI, Okt 2025) | LLM tanpa alat ditanya suhu rata-rata Juli 1991–2020 di titik darat global, dicek terhadap ERA5. RMSE sekitar 3–6 °C, dan konteks nama tempat menurunkan galat sekitar 27%. | Contoh terdekat untuk cara menjawab "tanpa alat". Hanya suhu dan tanpa agen. |
| [GCA Framework](https://arxiv.org/html/2604.12306) (MBZUAI, 2026) | Dataset dan agen iklim untuk negara Teluk, sekitar 200 ribu soal, alat berbasis ERA5 dan sumber lain. | Contoh bahwa benchmark regional diterima. Rencana ini lebih kecil dan fokus pada ketepatan angka. |
| [ClimaQA](https://arxiv.org/html/2410.16701v2) (UC San Diego) | Soal dari buku teks iklim, tanpa data numerik. | Menguji pengetahuan, bukan kemampuan mengolah data. |
| [CLIMATEAGENT](https://arxiv.org/pdf/2511.20109) dan [ClimAgent](https://arxiv.org/pdf/2604.16922v1) (HKUST) | Agen yang mengunduh data dan menulis laporan analisis, dinilai LLM juri skala 1–10. | Rencana ini mencocokkan angka dengan jawaban yang dihitung, bukan menilai laporan. |
| [CMIP-Forge](https://arxiv.org/html/2606.17076) (AWI, 2026) | Agen yang mengambil ERA5 dan CMIP6, lalu mencatat kegagalannya. | Bukan benchmark, tetapi daftar kegagalannya berguna untuk analisis kesalahan. |
| Server MCP ERA5: [era5-mcp-server](https://glama.ai/mcp/servers/swnesbitt/era5-mcp-server), [Eurus](https://huggingface.co/spaces/CliDyn/Eurus/blob/main/src/eurus/server.py) | Sudah ada server MCP untuk ERA5. Yang pertama memakai CDS dan tercatat tidak aktif, Eurus butuh kunci Arraylake. | Jangan klaim "MCP ERA5 pertama". MCP di rencana ini dibuat tipis khusus untuk benchmark. |

Catatan pencarian: pencarian dilakukan di web, arXiv, Hugging Face, dan direktori MCP. [MCP BMKG](https://mcpservers.org/servers/ezkielynagroup/mcp-bmkg) yang ada hanya berisi prakiraan 3 hari dan gempa, bukan data historis. Pencarian ini belum menyeluruh, jadi minggu 1 mengulanginya di Google Scholar dan Semantic Scholar.

## Cakupan benchmark

- **Lokasi:** sekitar 40 titik (ibu kota provinsi ditambah beberapa kota) dan 8 wilayah besar (Jawa, Sumatra, Kalimantan, Sulawesi, Papua, Bali–Nusa Tenggara, Maluku, seluruh Indonesia). Koordinat dan batas kotaknya diterbitkan dalam satu file, supaya soal tidak ambigu.
- **Variabel:** suhu 2 m dan curah hujan total. Angin 10 m hanya kalau ada waktu.
- **Periode:** 1991–2024, dengan normal 1991–2020 sebagai acuan anomali.
- **Bahasa:** semua soal dalam bahasa Indonesia, ditambah 50 soal versi bahasa Inggris untuk pertanyaan riset 3.

| Jenis soal | Contoh | Jumlah |
|---|---|---|
| Nilai bulanan di satu titik | Berapa rata-rata suhu di Bogor pada Januari 2020? | 30 |
| Rata-rata wilayah | Berapa rata-rata curah hujan bulanan Pulau Jawa pada 2019? | 25 |
| Peringkat atau perbandingan | Bulan apa yang paling kering di Kupang selama 2015–2024? | 25 |
| Anomali terhadap normal | Seberapa jauh curah hujan Agustus 2015 di Palembang di bawah normal 1991–2020? | 25 |
| Tren | Berapa tren suhu tahunan Jakarta 1991–2024 per dekade? | 15 |
| Kejadian harian | Berapa hari hujan 50 mm atau lebih di Medan sepanjang 2021? | 20 |
| Tidak bisa dijawab | Berapa curah hujan Bandung pada Desember 2030? | 10 |

Soal dibuat dari template oleh skrip, dan skrip yang sama menghitung jawaban benarnya. Setelah itu soal diparafrasekan ke bahasa sehari-hari, lalu minimal 40 soal dicek manual.

## Data ERA5

- **[ARCO-ERA5 di Google Cloud](https://github.com/google-research/arco-era5):** Zarr per jam, 0,25°, bisa dibaca tanpa akun. **Dipilih** setelah pilot (lihat [`pilot-2026-12.md`](pilot-2026-12.md)).
- **Copernicus CDS:** perlu akun gratis dan persetujuan lisensi. Kelebihannya bisa memotong wilayah di server.
- **[Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api):** ERA5 per titik tanpa kunci untuk penggunaan non-komersial. Dipakai hanya untuk cek silang, bukan sebagai sumber jawaban benar.

Dua jebakan yang sekaligus layak jadi soal: curah hujan ERA5 bersatuan meter, bukan milimeter, dan waktu ERA5 dalam UTC, bukan WIB, sehingga batas "satu hari" harus ditetapkan di soal.

Batas penting: jawaban benar berarti "menurut ERA5", bukan menurut kenyataan. Studi alat ukur hujan di Asia Tenggara ([Xie dkk., PLOS One 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11936298/)) menemukan ERA5 cenderung kelebihan hujan, paling jelas di Sumatra, Kalimantan, dan Papua.

## Cara menjawab yang dibandingkan

1. **Tanpa alat:** model menjawab dari ingatan, boleh bilang tidak tahu.
2. **LLM dengan MCP ERA5:** empat alat, yaitu cari lokasi dari daftar, nilai bulanan, statistik wilayah, dan hitung hari di atas ambang. Definisi alat diterbitkan, karena desain alat ikut memengaruhi hasil.
3. **Agen penulis kode:** sandbox Python dengan xarray dan pandas, membaca file data yang sama, tanpa alat jadi.

Model: satu model komersial kelas murah lewat API dan satu model open-weight (misalnya Qwen), dipakai sama di ketiga cara supaya perbedaan datang dari aksesnya. Opsional satu model frontier pada 50 soal. Suhu sampling 0, satu run penuh, ditambah 3 ulangan pada 30 soal untuk melihat variasi. Biaya API dihitung dari pilot sebelum run penuh.

## Yang diukur

- **Tepat dalam toleransi (Hit@tol):** suhu dalam ±0,3 °C, hujan dalam ±5%, jumlah hari dan peringkat harus tepat. Istilah ini sama dengan Hit@tol di TerraBench, jadi hasilnya bisa disandingkan.
- **Besar galat:** median galat absolut dan relatif.
- **Salah satuan:** meter lawan milimeter, Kelvin lawan Celsius.
- **Salah wilayah atau periode:** dibaca dari log argumen alat atau kode.
- **Angka karangan:** jawaban berupa angka yang tidak berasal dari keluaran alat atau kode. Untuk cara tanpa alat: seberapa sering memberi angka pasti dibanding mengaku tidak tahu.
- **Penolakan yang benar:** pada 10 soal yang tidak bisa dijawab.
- **Biaya:** token, waktu, dan jumlah panggilan alat per soal.

## Rencana per minggu

| Minggu | Yang dikerjakan | Hasil yang bisa dicek |
|---|---|---|
| 1 | Ulangi cek literatur di Google Scholar dan Semantic Scholar, baca penuh TerraBench, Zephyrus, Climate Knowledge in LLMs dan GCA. Kunci pertanyaan riset. | Catatan 1 halaman, repo dengan README |
| 2 | Uji ARCO-ERA5 lawan CDS, pilih jalur, ambil suhu dan hujan 1991–2024. | Skrip unduh dan file data |
| 3 | Buat daftar 40 lokasi dan 8 wilayah, cek silang 3 kota dengan Open-Meteo. | File lokasi, catatan cek silang |
| 4 | Tulis template 7 jenis soal dan generator jawaban benar, lengkap dengan unit test. | 150 soal versi 0.1 |
| 5 | Parafrase ke bahasa sehari-hari, cek manual minimal 40 soal, terjemahkan 50 soal ke Inggris. Bekukan versi 1.0. | Benchmark 1.0 |
| 6 | Bangun server MCP ERA5 dengan 4 alat dan harness evaluasi yang mencatat semua panggilan. Pilot cara 1 dan 2 pada 20 soal, hitung biaya. | MCP, harness, perkiraan biaya |
| 7 | Siapkan sandbox agen kode, pilot cara 3 pada 20 soal, buat skor otomatis. | Skor pilot ketiga cara |
| 8 | Run penuh 3 cara × 2 model, ditambah 3 ulangan pada 30 soal. | Hasil mentah dan tabel skor |
| 9 | Baca 40 jawaban salah, susun jenis kesalahan, buat grafik. | Taksonomi kesalahan |
| 10 | Tulis laporan teknis 6–8 halaman. | Draf laporan |
| 11–12 | Cadangan, lalu rilis repo, dataset, dan laporan. | Rilis publik |

## Yang akan diterbitkan

- **Repo GitHub (ini):** skrip data, generator soal, server MCP, harness, dan skor.
- **Dataset:** soal, jawaban benar, daftar lokasi, dengan lisensi data yang sesuai syarat sumber ERA5.
- **Laporan teknis:** PDF di repo.

## Risiko dan cara menahannya

- **Cakupan melebar:** kunci di 2 variabel dan 150 soal. Ide baru masuk daftar "versi 2".
- **Data terlalu besar:** simpan agregat harian/bulanan saja (sudah dilakukan lewat kubus).
- **ERA5 bukan kenyataan:** tulis batas ini di laporan. Perbandingan dengan stasiun BMKG bisa jadi versi berikutnya.
- **Soal ambigu:** batas wilayah, zona waktu, dan satuan ditetapkan di soal dan di file lokasi.
- **Hasil bergantung desain alat:** terbitkan definisi alat. Opsional uji juga salah satu MCP ERA5 yang sudah ada.
- **Biaya API membengkak:** pilot dulu, run penuh hanya setelah biayanya jelas.
