"""Hitung jawaban benar soal pilot dari ARCO-ERA5 (Google Cloud, Zarr publik, tanpa akun).

Jalankan: python scripts/ground_truth.py   (butuh internet; lihat requirements.txt)
Hasil   : results/pilot/ground_truth.json + potongan NetCDF kecil di data/cache/ (tidak di-commit).
"""
import json, time
import numpy as np, pandas as pd, xarray as xr
from _paths import CACHE, RESULTS_PILOT

STORE = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
KOTA = {"Jakarta": (-6.20, 106.85), "Bogor": (-6.60, 106.80), "Bandung": (-6.91, 107.61),
        "Semarang": (-6.99, 110.42), "Surabaya": (-7.25, 112.75)}
BOX = dict(lat=(-6.75, -6.00), lon=(106.50, 107.25))  # Jabodetabek
# kotak kecil yang memuat semua titik, supaya yang disimpan di memori sedikit
SUB = dict(latitude=slice(-6.0, -7.5), longitude=slice(106.5, 113.0))

def buka():
    # chunks=None: tanpa dask (graf dask untuk 1,3 juta jam x ratusan variabel bikin memori habis)
    return xr.open_zarr(STORE, chunks=None, storage_options={"token": "anon"})

def sel_grid(lat, lon):
    # ERA5 0,25 derajat: lat 90..-90, lon 0..359.75
    return round(lat * 4) / 4, round(lon * 4) / 4

def ambil(ds, var, t0, t1, tag):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{tag}.nc"
    if f.exists():
        return xr.open_dataarray(f)
    t = time.time()
    from concurrent.futures import ThreadPoolExecutor
    lazy = ds[var].sel(**SUB)
    idx = np.nonzero((ds.time.values >= np.datetime64(t0)) & (ds.time.values <= np.datetime64(t1)))[0]
    # 1 chunk = 1 jam seluruh bumi (~2,3 MB); baca paralel, simpan potongan Indonesia saja
    with ThreadPoolExecutor(32) as ex:
        arrs = list(ex.map(lambda i: lazy.isel(time=int(i)).values, idx))
    da = xr.DataArray(np.stack(arrs), dims=lazy.dims,
                      coords={"time": ds.time.values[idx], "latitude": lazy.latitude, "longitude": lazy.longitude}, name=var)
    print(f"  {tag}: {da.sizes['time']} jam dibaca dalam {time.time()-t:.0f} s")
    da.to_netcdf(f); return da

def jan_t2m_wib(ds, tahun):
    # hari WIB = UTC+7 -> Januari WIB = 31 Des 17 UTC s/d 31 Jan 16 UTC
    return ambil(ds, "2m_temperature", f"{tahun-1}-12-31T17", f"{tahun}-01-31T16", f"t2m_jan{tahun}") - 273.15

def jan_tp_wib(ds, tahun):
    # tp jam t = akumulasi (t-1, t] UTC; interval WIB = (t+6, t+7] -> hari WIB = floor(t+6h)
    da = ambil(ds, "total_precipitation", f"{tahun-1}-12-31T18", f"{tahun}-01-31T17", f"tp_jan{tahun}")
    return (da.clip(min=0) * 1000.0)  # meter -> mm

def main():
    ds = buka()
    out = {"sumber": STORE, "dihitung_utc": pd.Timestamp.now(tz="UTC").isoformat(), "jawaban": {}, "grid": {}}
    lsm = ds["land_sea_mask"].sel(time="2020-01-01T00:00").sel(**SUB).load()
    zs = (ds["geopotential_at_surface"].sel(time="2020-01-01T00:00").sel(**SUB).load() / 9.80665) if "geopotential_at_surface" in ds else None
    for k, (la, lo) in KOTA.items():
        g = sel_grid(la, lo)
        out["grid"][k] = {"titik": [la, lo], "sel": list(g), "land_sea_mask": round(float(lsm.sel(latitude=g[0], longitude=g[1])), 2),
                          "elevasi_sel_m": None if zs is None else round(float(zs.sel(latitude=g[0], longitude=g[1])))}
    print("grid:", out["grid"])

    t20 = jan_t2m_wib(ds, 2020)
    gb = out["grid"]["Bogor"]["sel"]
    p1 = float(t20.sel(latitude=gb[0], longitude=gb[1]).mean())
    out["jawaban"]["P1"] = {"nilai": round(p1, 2), "satuan": "degC", "n_jam": int(t20.sizes["time"])}

    tp = jan_tp_wib(ds, 2020)
    tot = tp.sum("time")
    box = tot.sel(latitude=slice(BOX["lat"][1], BOX["lat"][0]), longitude=slice(*BOX["lon"]))
    m = lsm.sel(latitude=box.latitude, longitude=box.longitude) >= 0.5
    w = np.cos(np.deg2rad(box.latitude)) * m
    p2 = float((box * w).sum() / w.sum())
    out["jawaban"]["P2"] = {"nilai": round(p2, 1), "satuan": "mm", "n_sel_darat": int(m.sum())}

    tot_kota = {k: round(float(tot.sel(latitude=v["sel"][0], longitude=v["sel"][1])), 1) for k, v in out["grid"].items()}
    out["jawaban"]["P3"] = {"urutan": sorted(tot_kota, key=tot_kota.get, reverse=True), "nilai_mm": tot_kota}

    gj = out["grid"]["Jakarta"]["sel"]
    s = tp.sel(latitude=gj[0], longitude=gj[1]).to_series()
    harian = s.groupby((s.index + pd.Timedelta(hours=6)).floor("D")).sum()
    assert len(harian) == 31, len(harian)
    out["jawaban"]["P5"] = {"nilai": int((harian >= 50).sum()), "satuan": "hari",
                             "hari_terbesar_mm": {str(d.date()): round(v, 1) for d, v in harian.nlargest(3).items()}}

    normal = []
    for th in range(1991, 2021):
        normal.append(float(jan_t2m_wib(ds, th).sel(latitude=gb[0], longitude=gb[1]).mean()))
    nrm = float(np.mean(normal))
    out["jawaban"]["P4"] = {"nilai": round(p1 - nrm, 2), "satuan": "degC", "normal_1991_2020": round(nrm, 2),
                             "jan_per_tahun": dict(zip(range(1991, 2021), [round(x, 2) for x in normal]))}
    out["jawaban"]["P6"] = {"nilai": None, "menolak": True, "atribut_store": dict(ds.attrs)}
    RESULTS_PILOT.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(RESULTS_PILOT / "ground_truth.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out["jawaban"].items() if k != "P4"}, indent=1)[:2000])
    print("P4", out["jawaban"]["P4"]["nilai"], out["jawaban"]["P4"]["normal_1991_2020"])

if __name__ == "__main__":
    main()
