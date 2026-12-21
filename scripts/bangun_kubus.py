"""Bangun "kubus Indonesia": ERA5 harian 0,25 derajat, 1991-2024, dari ARCO-ERA5 (Google Cloud, publik, tanpa akun).

Isi per tahun (NetCDF, float32, terkompresi zlib):
  t2m_mean, t2m_min, t2m_max  [degC]  dari 24 nilai suhu 2 m jam-an per hari WIB
  tp                          [mm]    total hujan harian WIB (jumlah 24 akumulasi 1 jam)
Hari = hari kalender WIB (UTC+7), sama dengan pilot:
  suhu : jam UTC t masuk hari floor(t + 7 jam)  -> hari D = 17 UTC (D-1) .. 16 UTC D
  hujan: nilai jam t = akumulasi (t-1, t] UTC = (t+6, t+7] WIB -> hari floor(t + 6 jam)
         -> hari D = jam 18 UTC (D-1) .. 17 UTC D
Kotak: lintang 6 LU .. 11 LS, bujur 95 .. 141 BT (69 x 185 sel).

Trik baca: satu potongan ARCO = 1 jam seluruh bumi (blosc lz4, blok 512 KB). Baris lintang Indonesia
hanya ada di 2 dari 8 blok, jadi skrip mengambil header + 2 blok itu saja lewat HTTP range
(~0,6 MB, bukan 2,3 MB) lalu mendekompresi sendiri. Tiap tahun dicek ulang beberapa jam dengan
dekompresi penuh. Kalau cara cepat gagal, otomatis pakai baca penuh.

Jalankan:  python scripts/bangun_kubus.py [tahun_awal tahun_akhir] [--out DIR] [--proses 3]
           (default keluaran: data/kubus/; simpan log: ... | tee results/kubus/log_bangun.txt)
Bisa dilanjut: tahun yang file-nya sudah ada dilewati.
PERINGATAN: 34 tahun = ~350 GB ditarik dari jaringan (~22 menit dari mesin cloud, bisa berjam-jam
dari koneksi rumahan). Coba dulu satu tahun, misalnya: python scripts/bangun_kubus.py 2020 2020
"""
import argparse, os, struct, time
import numpy as np, pandas as pd, xarray as xr
from _paths import KUBUS

STORE = "gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
R0, R1 = 336, 405      # baris lintang: 90 - 6 = 84 -> 84*4 = 336 (6,0 LU) .. 404 (-11,0)
C0, C1 = 380, 565      # kolom bujur: 95*4 = 380 .. 564 (141,0)
LAT = 90.0 - np.arange(R0, R1) * 0.25
LON = np.arange(C0, C1) * 0.25
ROWB = 1440 * 4
T0 = np.datetime64("1900-01-01T00", "h")   # indeks waktu ARCO = jam sejak 1900-01-01 00 UTC (dicek di cek_indeks)
VARS = {"t2m": "2m_temperature", "tp": "total_precipitation"}

_fs = None
def fs():
    global _fs
    if _fs is None:
        import gcsfs
        _fs = gcsfs.GCSFileSystem(token="anon")
    return _fs

def baca_penuh(var, i):
    from numcodecs import Blosc
    b = fs().cat(f"{STORE}/{var}/{i}.0.0")
    return np.frombuffer(Blosc().decode(b), "<f4").reshape(721, 1440)[R0:R1, C0:C1].copy()

def baca_cepat(var, i):
    import lz4.block
    p = f"{STORE}/{var}/{i}.0.0"
    h = fs().cat_file(p, start=0, end=16 + 4 * 64)
    ver, verlz, flags, ts, nbytes, bs, cbytes = struct.unpack("<BBBBiii", h[:16])
    if flags & 0x2 or flags & 0x4 or (flags >> 5) != 1 or ts != 4 or nbytes != 721 * 1440 * 4:
        return baca_penuh(var, i)          # format lain (memcpy/bitshuffle/bukan lz4): cara aman
    nb = -(-nbytes // bs)
    bst = struct.unpack(f"<{nb}i", h[16:16 + 4 * nb])
    b0, b1 = (R0 * ROWB) // bs, (R1 * ROWB - 1) // bs
    s = bst[b0]; e = bst[b1 + 1] if b1 + 1 < nb else cbytes
    body = fs().cat_file(p, start=s, end=e)
    split = not (flags & 0x10)
    raw = bytearray()
    for k in range(b0, b1 + 1):
        bsz = bs if k < nb - 1 else nbytes - bs * (nb - 1)
        off = bst[k] - s
        nstr = ts if (split and bsz % ts == 0 and bsz // ts >= 128) else 1
        neb = bsz // nstr; parts = []
        for _ in range(nstr):
            cs = struct.unpack("<i", body[off:off + 4])[0]; off += 4
            d = body[off:off + cs]; off += cs
            parts.append(d if cs == neb else lz4.block.decompress(d, uncompressed_size=neb))
        blk = b"".join(parts)
        if flags & 0x1:   # byte-shuffle: balikkan urutan byte
            blk = np.frombuffer(blk, np.uint8).reshape(ts, bsz // ts).T.tobytes()
        raw += blk
    a = np.frombuffer(bytes(raw), "<f4")
    st = R0 * 1440 - b0 * bs // 4
    return a[st:st + (R1 - R0) * 1440].reshape(R1 - R0, 1440)[:, C0:C1].copy()

def baca_jam(var, idx, nthread):
    from concurrent.futures import ThreadPoolExecutor
    def f(i):
        for coba in range(5):
            try:
                return baca_cepat(var, i)
            except Exception:
                if coba == 4: raise
                time.sleep(2 * (coba + 1))
    with ThreadPoolExecutor(nthread) as ex:
        return np.stack(list(ex.map(f, idx)))

def satu_tahun(th, out, nthread=160):
    fn = os.path.join(out, f"era5_indonesia_harian_{th}.nc")
    if os.path.exists(fn):
        return th, "sudah ada", 0
    t = time.time()
    jam0 = np.datetime64(f"{th-1}-12-31T17", "h"); jam1 = np.datetime64(f"{th}-12-31T17", "h")
    idx = np.arange((jam0 - T0).astype(int), (jam1 - T0).astype(int) + 1)   # 17 UTC 31 Des th-1 .. 17 UTC 31 Des th
    hari = pd.date_range(f"{th}-01-01", f"{th}-12-31", freq="D"); nd = len(hari)
    assert len(idx) == nd * 24 + 1
    # cek kebenaran trik baca: beberapa jam dibandingkan dengan dekompresi penuh
    for i in idx[[0, len(idx) // 2, -1]]:
        for v in VARS.values():
            assert np.array_equal(baca_cepat(v, int(i)), baca_penuh(v, int(i))), (th, v, i)
    T = baca_jam(VARS["t2m"], idx[:-1], nthread)          # 17 UTC (D-1) .. 16 UTC D  -> 24 jam per hari WIB
    P = baca_jam(VARS["tp"], idx[1:], nthread)            # 18 UTC (D-1) .. 17 UTC D
    assert not np.isnan(T).any() and not np.isnan(P).any(), "ada NaN"
    T = T.reshape(nd, 24, R1 - R0, C1 - C0) - 273.15      # K -> degC
    P = np.clip(P, 0, None).reshape(nd, 24, R1 - R0, C1 - C0) * 1000.0   # m -> mm, negatif kecil (artefak) -> 0
    ds = xr.Dataset(
        {"t2m_mean": (("time", "latitude", "longitude"), T.mean(1).astype("f4"),
                      {"units": "degC", "long_name": "suhu 2 m rata-rata harian (24 nilai jam-an, hari WIB)"}),
         "t2m_min": (("time", "latitude", "longitude"), T.min(1).astype("f4"),
                     {"units": "degC", "long_name": "suhu 2 m minimum harian dari 24 nilai jam-an (hari WIB)"}),
         "t2m_max": (("time", "latitude", "longitude"), T.max(1).astype("f4"),
                     {"units": "degC", "long_name": "suhu 2 m maksimum harian dari 24 nilai jam-an (hari WIB)"}),
         "tp": (("time", "latitude", "longitude"), P.sum(1).astype("f4"),
                {"units": "mm", "long_name": "curah hujan total harian (hari WIB 00-24)"})},
        coords={"time": hari, "latitude": ("latitude", LAT, {"units": "degrees_north"}),
                "longitude": ("longitude", LON, {"units": "degrees_east"})},
        attrs={"sumber": "ERA5 hourly 0.25 deg via ARCO-ERA5 gs://" + STORE,
               "definisi_hari": "hari kalender WIB (UTC+7). Suhu: jam UTC 17 (D-1)..16 D. Hujan: akumulasi jam yang berakhir 18 UTC (D-1)..17 UTC D = periode WIB D 00:00-24:00",
               "kotak": "6 LU .. 11 LS, 95 .. 141 BT", "dibuat_utc": pd.Timestamp.now(tz="UTC").isoformat(),
               "catatan": "Nilai = rata-rata sel ~28 km, bukan stasiun. Disimpan dengan kuantisasi least_significant_digit=2 (presisi ~0,008).",
               "atribusi": "Contains modified Copernicus Climate Change Service information"})
    enc = {v: {"zlib": True, "complevel": 4, "shuffle": True, "least_significant_digit": 2,
               "chunksizes": (min(nd, 31), R1 - R0, C1 - C0)} for v in ds.data_vars}
    tmp = fn + ".tmp"
    ds.to_netcdf(tmp, encoding=enc, format="NETCDF4")
    os.replace(tmp, fn)
    return th, "selesai", time.time() - t

def statis(out):
    fn = os.path.join(out, "era5_indonesia_statis.nc")
    if os.path.exists(fn): return
    i = int((np.datetime64("2020-01-01T00", "h") - T0).astype(int))
    lsm = baca_penuh("land_sea_mask", i); z = baca_penuh("geopotential_at_surface", i)
    ds = xr.Dataset({"lsm": (("latitude", "longitude"), lsm, {"units": "1", "long_name": "fraksi darat sel (0 = laut, 1 = darat)"}),
                     "elevasi": (("latitude", "longitude"), (z / 9.80665).astype("f4"), {"units": "m", "long_name": "elevasi rata-rata sel = geopotensial permukaan / g"})},
                    coords={"latitude": LAT, "longitude": LON}, attrs={"sumber": "ERA5 invariant fields via ARCO-ERA5, diambil pada 2020-01-01 00 UTC"})
    ds.to_netcdf(fn)

def cek_indeks():
    ds = xr.open_zarr("gs://" + STORE, chunks=None, storage_options={"token": "anon"})
    t = ds.time.values.astype("datetime64[h]")
    assert t[0] == T0 and (np.diff(t) == np.timedelta64(1, "h")).all(), "indeks waktu ARCO bukan jam-an kontinu dari 1900"
    assert np.allclose(ds.latitude.values[R0:R1], LAT) and np.allclose(ds.longitude.values[C0:C1], LON)
    return dict(ds.attrs)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("awal", nargs="?", type=int, default=1991); ap.add_argument("akhir", nargs="?", type=int, default=2024)
    ap.add_argument("--out", default=str(KUBUS))
    ap.add_argument("--proses", type=int, default=3); ap.add_argument("--thread", type=int, default=160)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    print("atribut store:", cek_indeks(), flush=True)
    statis(a.out)
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    with ProcessPoolExecutor(a.proses, mp_context=mp.get_context("spawn")) as ex:
        futs = [ex.submit(satu_tahun, th, a.out, a.thread) for th in range(a.awal, a.akhir + 1)]
        for f in futs:
            th, st, dt = f.result()
            print(f"{th}: {st} ({dt:.0f} s)", flush=True)
