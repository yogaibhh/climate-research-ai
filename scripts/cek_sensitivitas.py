"""Cek seberapa sensitif jawaban terhadap pilihan definisi (zona waktu, definisi hari).

Jalankan: python scripts/cek_sensitivitas.py   (butuh internet ke ARCO-ERA5; jalankan ground_truth.py dulu)
Hasil   : results/pilot/sensitivitas.json
"""
import json
import pandas as pd
import ground_truth as gt
from _paths import RESULTS_PILOT

ds = gt.buka()
g = json.load(open(RESULTS_PILOT / "ground_truth.json"))
gj, gb = g["grid"]["Jakarta"]["sel"], g["grid"]["Bogor"]["sel"]
out = {}
# 1) hujan Jakarta: 30 Des 2019 - 1 Feb 2020, untuk definisi hari BMKG (07-07 WIB) vs hari kalender WIB
tp = gt.ambil(ds, "total_precipitation", "2019-12-30T18", "2020-02-01T17", "tp_dec2019_feb2020").clip(min=0) * 1000
s = tp.sel(latitude=gj[0], longitude=gj[1]).to_series()
kal = s.groupby((s.index + pd.Timedelta(hours=6)).floor("D")).sum()          # 00-24 WIB
bmkg = s.groupby((s.index + pd.Timedelta(hours=6 - 7)).floor("D") + pd.Timedelta(days=1)).sum()  # 07 WIB hari-1 s/d 07 WIB hari ini, dicatat di tanggal pengamatan
jan = lambda x: x[(x.index >= "2020-01-01") & (x.index <= "2020-01-31")]
out["P5_hari_kalender_WIB"] = int((jan(kal) >= 50).sum())
out["P5_hari_pengamatan_BMKG_07_07"] = int((jan(bmkg) >= 50).sum())
out["hujan_31Des_1Jan_kalender_mm"] = {str(d.date()): round(v, 1) for d, v in kal["2019-12-31":"2020-01-01"].items()}
out["hujan_pengamatan_1Jan_07_07_mm"] = round(float(bmkg["2020-01-01"]), 1)
# 2) suhu Bogor: bulan WIB vs bulan UTC
t = gt.ambil(ds, "2m_temperature", "2020-01-01T00", "2020-01-31T23", "t2m_jan2020_utc") - 273.15
out["P1_bulan_UTC"] = round(float(t.sel(latitude=gb[0], longitude=gb[1]).mean()), 2)
out["P1_bulan_WIB"] = g["jawaban"]["P1"]["nilai"]
# 3) titik vs sel tetangga (Jakarta 0,25 derajat)
nb = tp.sel(time=slice("2019-12-31T18", "2020-01-31T17")).sum("time").sel(latitude=[-6.0, -6.25, -6.5], longitude=[106.75, 107.0])
out["P2_sel_sekitar_Jakarta_mm"] = {f"{la},{lo}": round(float(nb.sel(latitude=la, longitude=lo)), 1) for la in nb.latitude.values for lo in nb.longitude.values}
json.dump(out, open(RESULTS_PILOT / "sensitivitas.json", "w"), indent=1)
print(json.dumps(out, indent=1))
