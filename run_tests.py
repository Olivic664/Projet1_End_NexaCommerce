"""Test runner manuel — contourne l'absence de pytest."""
import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import pandas as pd
import numpy as np
from pathlib import Path
from nexacommerce.data_loader import DataLoader, DataLoadError
from nexacommerce.data_inspector import inspect_dataset, compute_quality_score
from nexacommerce.data_cleaner import (
    normalize_phone, normalize_city, normalize_status,
    normalize_category, normalize_date, detect_outliers_iqr,
)

passed = 0
failed = 0

def test(name, condition):
    global passed, failed
    try:
        if condition:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")
    except Exception as e:
        failed += 1
        print(f"  ERROR {name} -> {e}")

def test_raises(name, exc_type, fn):
    global passed, failed
    try:
        fn()
        failed += 1
        print(f"  FAIL  {name} (no exception)")
    except exc_type:
        passed += 1
        print(f"  PASS  {name}")
    except Exception as e:
        failed += 1
        print(f"  ERROR {name} -> {type(e).__name__}: {e}")

# ── Setup temp CSV ──
tmpdir = tempfile.mkdtemp()
with open(os.path.join(tmpdir, "sample.csv"), "w") as f:
    f.write("id,name,value\n1,Alice,100\n2,Bob,200\n3,Charlie,300\n")

loader = DataLoader(data_dir=Path(tmpdir))

# ══════════════════════════════════════════════
print("\n=== DataLoader Tests ===")
# ══════════════════════════════════════════════
df = loader.load_csv("sample")
test("load_csv success", isinstance(df, pd.DataFrame) and len(df) == 3)
test("load_csv columns", list(df.columns) == ["id", "name", "value"])

test_raises("load_csv file not found", DataLoadError,
            lambda: DataLoader(data_dir=Path(tmpdir)).load_csv("nonexistent"))

df2 = loader.load_csv("sample", use_cache=True)
test("load_csv cache returns copy", df is not df2 and df.equals(df2))

chunks = list(loader.iter_chunks("sample", chunksize=2))
test("iter_chunks count", len(chunks) == 2)
test("iter_chunks sizes", len(chunks[0]) == 2 and len(chunks[1]) == 1)

test("get_row_count", loader.get_row_count("sample") == 3)

loader.clear_cache()
test("clear_cache", len(loader._cache) == 0)

test("repr", "DataLoader" in repr(loader))

# ══════════════════════════════════════════════
print("\n=== DataInspector Tests ===")
# ══════════════════════════════════════════════
sample_df = pd.DataFrame({
    "id": [1, 2, 3, 4, 5],
    "name": ["Alice", "Bob", None, "Diana", "Eve"],
    "value": [100.0, 200.0, np.nan, 400.0, 500.0],
    "city": ["Douala", "Douala", "Yaoundé", "Yaoundé", "Douala"],
})

r = inspect_dataset(sample_df, "test")
test("report structure", set(r.keys()) == {
    "name", "metadata", "types", "missing",
    "duplicates", "unique_counts", "summary"
})
test("metadata n_rows", r["metadata"]["n_rows"] == 5)
test("metadata n_cols", r["metadata"]["n_cols"] == 4)
test("missing name detected", "name" in r["missing"] and r["missing"]["name"]["count"] == 1)
test("missing value detected", "value" in r["missing"] and r["missing"]["value"]["count"] == 1)

df_dup = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
r_dup = inspect_dataset(df_dup)
test("duplicates detected", r_dup["duplicates"]["total_duplicates"] == 1)

test("summary numeric only", "id" in r["summary"] and "name" not in r["summary"])

score = compute_quality_score(r)
test("quality_score range", 0 <= score <= 100)

clean_df = pd.DataFrame({"id": [1,2,3], "name": ["A","B","C"], "score": [10.0,20.0,30.0]})
test("quality_score perfect=100", compute_quality_score(inspect_dataset(clean_df)) == 100.0)

# ══════════════════════════════════════════════
print("\n=== DataCleaner Tests ===")
# ══════════════════════════════════════════════

# Phone
test("phone local", normalize_phone("691234567") == "691234567")
test("phone +237", normalize_phone("+237691234567") == "691234567")
test("phone 237", normalize_phone("237691234567") == "691234567")
test("phone dashes", normalize_phone("237-691-234-567") == "691234567")
test("phone spaces", normalize_phone("6 91 23 45 67") == "691234567")
test("phone parentheses", normalize_phone("(+237) 691234567") == "691234567")
test("phone 00237", normalize_phone("00237691234567") == "691234567")
test("phone None", normalize_phone(None) is None)
test("phone NaN", normalize_phone(float("nan")) is None)
test("phone malformed long", normalize_phone("00237 6 33581357 10 61 59") == "633581357")

# City
test("city lowercase", normalize_city("douala") == "Douala")
test("city uppercase", normalize_city("YAOUNDE") == "Yaoundé")
test("city spaces", normalize_city("  douala  ") == "Douala")
test("city None", normalize_city(None) is None)

# Status
test("status livré", normalize_status("livré") == "delivered")
test("status LIVRE", normalize_status("LIVRE") == "delivered")
test("status en_retard", normalize_status("en_retard") == "late")
test("status en retard", normalize_status("en retard") == "late")
test("status Annulé", normalize_status("Annulé") == "cancelled")
test("status En_cours", normalize_status("En_cours") == "in_progress")
test("status None", normalize_status(None) is None)

# Category
test("category epicerie", normalize_category("epicerie") == "Épicerie")
test("category PHARMACIE", normalize_category("PHARMACIE") == "Pharmacie")
test("category None", normalize_category(None) is None)

# Date
d = normalize_date("2024-06-07 14:31:00")
test("date ISO", d is not None and d.year == 2024 and d.month == 6)
d2 = normalize_date("2024/04/20 18:56")
test("date slash", d2 is not None and d2.year == 2024)
test("date None", normalize_date(None) is None)

# Outliers
s = pd.Series([10, 12, 11, 13, 100, 9, 14])
o = detect_outliers_iqr(s)
test("outlier detected", bool(o.iloc[4]) == True)

s2 = pd.Series([10, 11, 12, 13, 14])
test("no outlier normal data", detect_outliers_iqr(s2).sum() == 0)

s3 = pd.Series([10, 12, 11, 13, 18, 9, 14])
test("strict factor=3 no outlier", detect_outliers_iqr(s3, factor=3.0).sum() == 0)

# ══════════════════════════════════════════════
print(f"\n{'='*50}")
total = passed + failed
print(f"  RESULTATS : {passed}/{total} tests passés ({passed/total*100:.0f}%)")
if failed > 0:
    print(f"  {failed} tests échoués")
else:
    print("  TOUS LES TESTS PASSENT !")
print(f"{'='*50}\n")
