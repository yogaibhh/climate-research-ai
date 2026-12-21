"""Cek kubus Indonesia + buat agregat bulanan.

Jalankan: python scripts/cek_kubus.py [folder_kubus]     (default folder: data/kubus/)
Hasil   : results/kubus/cek_kubus.json  dan  <folder_kubus>/era5_indonesia_bulanan_1991_2024.nc
Butuh   : kubus harian lengkap (34 file) + era5_indonesia_statis.nc, dan results/pilot/ground_truth.json.
Memori  : semua tahun dimuat sekaligus (~2,5 GB).
"""
import json, os, sys, glob
import numpy as np, pandas as pd, xarray as xr
from _paths import KUBUS, RESULTS_PILOT, RESULTS_KUBUS

K = sys.argv[1] if len(sys.argv) > 1 else str(KUBUS)
GT = json.load(open(RESULTS_PILOT / "ground_truth.json"))
files = sorted(glob.glob(os.path.join(K, "era5_indonesia_harian_*.nc")))
if not files:
    sys.exit(f"Tidak ada file era5_indonesia_harian_*.nc di {K}. Bangun dulu: python scripts/bangun_kubus.py")
ds = xr.concat([xr.open_dataset(f).load() for f in files], dim="time")  # ~2,5 GB di memori
st = xr.open_dataset(os.path.join(K, "era5_indonesia_statis.nc"))
hasil = {"file": len(files)}
ok = lambda b: "LULUS" if b else "GAGAL"

# 1. kelengkapan
t = pd.DatetimeIndex(ds.time.values)
harus = pd.date_range(f"{t[0].year}-01-01", f"{t[-1].year}-12-31", freq="D")
nnan = {v: int(ds[v].isnull().sum()) for v in ds.data_vars}
hasil["1_kelengkapan"] = {"tahun": [int(t[0].year), int(t[-1].year)], "n_hari": len(t), "n_hari_seharusnya": len(harus),
                          "hari_hilang": len(harus.difference(t)), "hari_dobel": int(t.duplicated().sum()), "nan": nnan,
                          "status": ok(len(harus.difference(t)) == 0 and not t.duplicated().any() and sum(nnan.values()) == 0)}

# 2. satuan dan rentang
mn = {v: float(ds[v].min()) for v in ds.data_vars}; mx = {v: float(ds[v].max()) for v in ds.data_vars}
urut = bool(((ds.t2m_min <= ds.t2m_mean + 1e-3) & (ds.t2m_mean <= ds.t2m_max + 1e-3)).all())
loc_max = ds.tp.where(ds.tp == mx["tp"], drop=True)
hasil["2_satuan"] = {"min": mn, "max": mx, "min<=mean<=max": urut,
                     "hujan_harian_terbesar": {"mm": round(mx["tp"], 1), "tanggal": str(loc_max.time.values[0])[:10],
                                               "lat": float(loc_max.latitude[0]), "lon": float(loc_max.longitude[0])},
                     "status": ok(urut and mn["tp"] >= 0 and -15 < mn["t2m_min"] and mx["t2m_max"] < 45 and mx["tp"] < 1000)}

# 3. cocokkan dengan jawaban benar pilot (dihitung dari data jam-an, terpisah dari kubus)
G = GT["grid"]; J = GT["jawaban"]
def sel(k): return dict(latitude=G[k]["sel"][0], longitude=G[k]["sel"][1])
jan = ds.sel(time="2020-01")
p1 = float(jan.t2m_mean.sel(**sel("Bogor")).mean())
box = jan.tp.sum("time").sel(latitude=slice(-6.0, -6.75), longitude=slice(106.5, 107.25))
m = st.lsm.sel(latitude=box.latitude, longitude=box.longitude) >= 0.5
w = np.cos(np.deg2rad(box.latitude)) * m
p2 = float((box * w).sum() / w.sum())
p3 = {k: round(float(jan.tp.sel(**sel(k)).sum()), 1) for k in G}
hj = jan.tp.sel(**sel("Jakarta")).to_series()
jan_b = ds.t2m_mean.sel(**sel("Bogor")).sel(time=ds.time.dt.month == 1)
per_th = jan_b.groupby("time.year").mean().sel(year=slice(1991, 2020))
nrm = float(per_th.mean())
banding = {
  "P1_suhu_Bogor_Jan2020": [round(p1, 2), J["P1"]["nilai"]],
  "P2_hujan_Jabodetabek_Jan2020": [round(p2, 1), J["P2"]["nilai"]],
  "P3_hujan_5_kota": [p3, J["P3"]["nilai_mm"]],
  "P4_anomali_dan_normal": [[round(p1 - nrm, 2), round(nrm, 2)], [J["P4"]["nilai"], J["P4"]["normal_1991_2020"]]],
  "P5_hari_>=50mm_Jakarta": [int((hj >= 50).sum()), J["P5"]["nilai"]],
  "P5_hari_terbesar": [{str(d.date()): round(v, 1) for d, v in hj.nlargest(3).items()}, J["P5"]["hari_terbesar_mm"]],
}
selisih_jan = max(abs(round(float(per_th.sel(year=y)), 2) - J["P4"]["jan_per_tahun"][str(y)]) for y in range(1991, 2021))
cocok = (abs(p1 - J["P1"]["nilai"]) <= 0.01 and abs(p2 - J["P2"]["nilai"]) <= 0.2 and
         all(abs(p3[k] - J["P3"]["nilai_mm"][k]) <= 0.2 for k in p3) and int((hj >= 50).sum()) == J["P5"]["nilai"] and selisih_jan <= 0.011)
hasil["3_cocok_pilot"] = {"[kubus, pilot]": banding, "selisih_maks_30_Januari_Bogor": round(selisih_jan, 3), "status": ok(cocok)}

# 4. agregat bulanan (dipakai juga untuk cek musim)
bul = xr.Dataset({
    "t2m_mean": ds.t2m_mean.resample(time="MS").mean(), "t2m_min": ds.t2m_min.resample(time="MS").mean(),
    "t2m_max": ds.t2m_max.resample(time="MS").mean(), "tp": ds.tp.resample(time="MS").sum(),
    "n_hari": ds.tp.resample(time="MS").count().isel(latitude=0, longitude=0, drop=True)}).load()
for v, u, d in [("t2m_mean", "degC", "rata-rata bulanan suhu rata-rata harian"), ("t2m_min", "degC", "rata-rata bulanan suhu minimum harian"),
                ("t2m_max", "degC", "rata-rata bulanan suhu maksimum harian"), ("tp", "mm", "total hujan bulanan"), ("n_hari", "1", "jumlah hari")]:
    bul[v].attrs = {"units": u, "long_name": d + " (hari WIB)"}
bul.attrs = {"sumber": "diturunkan dari kubus harian era5_indonesia_harian_*.nc", "definisi_hari": "WIB (UTC+7)",
             "atribusi": "Contains modified Copernicus Climate Change Service information"}
fnb = os.path.join(K, "era5_indonesia_bulanan_1991_2024.nc")
bul.to_netcdf(fnb + ".tmp", encoding={v: {"zlib": True, "complevel": 4, "dtype": "float32" if v != "n_hari" else "int16"} for v in bul.data_vars})
os.replace(fnb + ".tmp", fnb)

darat = st.lsm >= 0.5
nama_bln = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
def klim_wil(lat, lon, hanya_darat=True):
    sub = bul.tp.sel(latitude=slice(*lat), longitude=slice(*lon))
    if hanya_darat: sub = sub.where(darat)
    w = np.cos(np.deg2rad(sub.latitude))
    s = sub.weighted(w).mean(("latitude", "longitude")).sel(time=slice("1991", "2020"))
    c = s.groupby("time.month").mean()
    return {nama_bln[i]: round(float(c[i]), 0) for i in range(12)}
jawa = klim_wil((-6.0, -8.75), (105.0, 114.5))
# Ambon: sel terdekat kota (-3,75; 128,25), hanya 18% darat, jadi tidak disaring darat (sama seperti aturan titik kota di pilot)
ambon = klim_wil((-3.75, -3.75), (128.25, 128.25), hanya_darat=False)
pontianak = klim_wil((0.25, -0.25), (109.0, 109.5))  # dekat khatulistiwa: diharapkan dua puncak (Mar-Mei dan Okt-Des), tidak dinilai
basah_jawa = max(jawa, key=jawa.get); kering_jawa = min(jawa, key=jawa.get)
basah_ambon = max(ambon, key=ambon.get)
hasil["4_musim"] = {
  "Jawa_darat_normal_bulanan_mm": jawa, "Jawa_terbasah": basah_jawa, "Jawa_terkering": kering_jawa,
  "Ambon_normal_bulanan_mm": ambon, "Ambon_terbasah": basah_ambon,
  "Pontianak_normal_bulanan_mm": pontianak,
  "status": ok(basah_jawa in ("Des", "Jan", "Feb") and kering_jawa in ("Jul", "Agu", "Sep") and basah_ambon in ("Mei", "Jun", "Jul", "Agu"))}

# 5. suhu vs elevasi (sel darat)
tm = ds.t2m_mean.sel(time=slice("1991", "2020")).mean("time").load()
d = darat.values & np.isfinite(tm.values)
el = st.elevasi.values[d]; tt = tm.values[d]
slope, icpt = np.polyfit(el / 1000, tt, 1)
imax = np.argmax(np.where(d, st.elevasi.values, -1e9)); r, c = np.unravel_index(imax, d.shape)
hasil["5_gunung"] = {"laju_penurunan_degC_per_km": round(float(slope), 2), "suhu_di_0m": round(float(icpt), 2),
                     "sel_tertinggi": {"lat": float(st.latitude[r]), "lon": float(st.longitude[c]), "elevasi_m": round(float(st.elevasi[r, c])),
                                       "suhu_rata2_1991_2020": round(float(tm[r, c]), 2)},
                     "Bandung_vs_Jakarta_degC": [round(float(tm.sel(**sel("Bandung"))), 2), round(float(tm.sel(**sel("Jakarta"))), 2)],
                     "status": ok(-7.5 < slope < -4.0)}

# 6. bonus: tren suhu tahunan darat Indonesia
ta = bul.t2m_mean.where(darat).weighted(np.cos(np.deg2rad(bul.latitude))).mean(("latitude", "longitude")).groupby("time.year").mean()
tr = np.polyfit(ta.year.values, ta.values, 1)[0] * 10
hasil["6_tren_suhu_darat"] = {"degC_per_dekade": round(float(tr), 2),
                              "per_tahun": {int(y): round(float(v), 2) for y, v in zip(ta.year.values, ta.values)}}
RESULTS_KUBUS.mkdir(parents=True, exist_ok=True)
json.dump(hasil, open(RESULTS_KUBUS / "cek_kubus.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in hasil.items() if k != "6_tren_suhu_darat"}, indent=1, ensure_ascii=False))
print("tren", hasil["6_tren_suhu_darat"]["degC_per_dekade"], "degC/dekade")
