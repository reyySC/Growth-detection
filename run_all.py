"""Run the full pipeline in order:  python run_all.py"""
import runpy
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(SRC))

STEPS = [
    "01_collect_data.py",
    "02_clean_data.py",
    "03_growth_comparison.py",
    "04_country_periods.py",
    "05_determinants_oecd.py",
]

for step in STEPS:
    print(f"\n=== {step} ===")
    runpy.run_path(str(SRC / step), run_name="__main__")
print("\nDone. Figures in output/figures, tables in output/tables.")
