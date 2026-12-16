#!/usr/bin/env bash
# Run Name Match on the inputs from linkage_prep.py (decision-log.md, D24). Name Match 1.2.1
# pins pandas 1.3, scikit-learn 1.0 and nmslib 2.1, so it runs in its own Python 3.8
# environment (NM_MAX_ROWS caps the rows model fitting loads; see below): NM_PYTHON, default .venv-namematch/bin/python in this folder, made with
#   uv venv --python 3.8 .venv-namematch && uv pip install --python .venv-namematch/bin/python namematch==1.2.1 pyyaml lxml_html_clean
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${NM_PYTHON:-.venv-namematch/bin/python}"
DIR="${1:-data/private/namematch}"
NM_DIR="$DIR" "$PY" - <<'PYEOF'
import os, yaml
import pandas as pd
import namematch.fit_model as fm
from namematch.utils.utils import load_parquet
from namematch.namematcher import NameMatcher
d = os.environ["NM_DIR"]
# NM_MAX_ROWS (D24): when model fitting would load more feature rows than memory holds, read
# them as float32 and keep a random sample of at most this many. Name Match trains on at most
# 3,000,000 rows (max_match_train_n), so a 4,000,000-row sample changes little. Row counts
# (loads that name columns) are read whole.
MAXR = int(os.environ.get("NM_MAX_ROWS", "0"))
if MAXR:
    def load_capped(files, cols=None, conditions_dict={}, sample=1):
        parts = []
        for f in files:
            df = load_parquet(f, cols, conditions_dict)
            if cols is None:
                df[df.select_dtypes("float64").columns] = df.select_dtypes("float64").astype("float32")
            parts.append(df)
        n = sum(len(x) for x in parts)
        frac = sample if cols is not None or not n else min(sample, MAXR / n)
        if frac < 1: parts = [x.sample(frac=frac, random_state=20261203) for x in parts]
        return pd.concat(parts).reset_index(drop=True)
    fm.load_parquet_list = load_capped
cfg = yaml.safe_load(open(f"{d}/config.yaml"))
NameMatcher(config=cfg, output_dir=f"{d}/output").run()
PYEOF
