"""Lokasi folder repo, dipakai bersama oleh semua skrip.

benchmark/pilot/  soal dan jawaban model (masukan)
results/          hasil kecil yang di-commit (JSON, CSV, log)
data/             data besar hasil unduhan/olahan (NetCDF), TIDAK di-commit
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH_PILOT = ROOT / "benchmark" / "pilot"
RESULTS_PILOT = ROOT / "results" / "pilot"
RESULTS_KUBUS = ROOT / "results" / "kubus"
DATA = ROOT / "data"
CACHE = DATA / "cache"
KUBUS = DATA / "kubus"
