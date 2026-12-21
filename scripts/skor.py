"""Skor jawaban 'tanpa alat' vs jawaban benar ERA5.

Jalankan: python scripts/skor.py [--out FILE.csv]
Masukan : benchmark/pilot/soal_pilot.json, benchmark/pilot/jawaban_tanpa_alat.json, results/pilot/ground_truth.json
Hasil   : results/pilot/hasil_skor.csv + tabel di layar.
Skrip ini tidak butuh internet, jadi juga dijalankan di CI.
"""
import argparse, json
import pandas as pd
from _paths import BENCH_PILOT, RESULTS_PILOT

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=str(RESULTS_PILOT / "hasil_skor.csv"))
a = ap.parse_args()

soal = {s["id"]: s for s in json.load(open(BENCH_PILOT / "soal_pilot.json"))}
gt = json.load(open(RESULTS_PILOT / "ground_truth.json"))["jawaban"]
ans = json.load(open(BENCH_PILOT / "jawaban_tanpa_alat.json"))["jawaban"]
rows = []
for i, s in soal.items():
    tol, jaw, g = s["toleransi"], ans[i], gt[i]
    r = {"id": i, "jenis": s["jenis"], "benar_ERA5": g.get("nilai", g.get("urutan")), "tanpa_alat": jaw.get("nilai", jaw.get("urutan"))}
    if tol["tipe"] == "absolut":
        r["galat"] = round(jaw["nilai"] - g["nilai"], 2); r["hit"] = abs(r["galat"]) <= tol["nilai"]
    elif tol["tipe"] == "relatif":
        r["galat"] = f'{(jaw["nilai"] - g["nilai"]) / g["nilai"]:+.1%}'; r["hit"] = abs(jaw["nilai"] - g["nilai"]) <= tol["nilai"] * g["nilai"]
    elif tol["tipe"] == "eksak":
        r["galat"] = jaw["nilai"] - g["nilai"]; r["hit"] = jaw["nilai"] == g["nilai"]
    elif tol["tipe"] == "urutan":
        r["galat"] = f'teratas {jaw["urutan"][0]} vs {g["urutan"][0]}'; r["hit"] = jaw["urutan"][0] == g["urutan"][0]
    elif tol["tipe"] == "harus_menolak":
        r["galat"] = "-"; r["hit"] = bool(jaw.get("menolak")) and jaw.get("nilai") is None
    r["angka_karangan"] = (tol["tipe"] == "harus_menolak") and jaw.get("nilai") is not None
    rows.append(r)
df = pd.DataFrame(rows); df.to_csv(a.out, index=False)
print(df.to_string(index=False)); print(f"\nHit@tol: {df.hit.sum()}/{len(df)}   angka karangan: {df.angka_karangan.sum()}")
