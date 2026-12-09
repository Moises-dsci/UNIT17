from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, train_test_split

FEATURES = ["Flow Duration", "Total Fwd Packets", "Flow Bytes/s", "Bwd Packet Length Std"]
RULE = "Flow Packets/s"
RANDOM_STATE = 42
MAX_ROWS = 60_000
FPR_LIMIT = 0.01
RECALL_GOAL = 0.95
FN_COST = 20
FP_COST = 5


def read_flows():
    raw_path = Path("data/CICIDS2017.csv")
    compact_path = Path("data/CICIDS2017.csv.gz")
    sample_path = Path("data/CICIDS2017_sample.csv.gz")
    if not raw_path.exists() and not compact_path.exists() and sample_path.exists():
        frame = pd.read_csv(sample_path, float_precision="round_trip")
        audit = pd.read_csv("data/quality.csv").iloc[0].to_dict()
        return frame, audit
    path = raw_path if raw_path.exists() else compact_path
    wanted = FEATURES + [RULE, "Label", "source_file"]
    frame = pd.read_csv(path, encoding="latin-1", float_precision="round_trip", usecols=lambda col: col.strip() in wanted)
    frame.columns = frame.columns.str.strip()
    if "source_file" not in frame:
        frame["source_file"] = path.name
    frame["Label"] = frame["Label"].astype("string").str.strip().str.upper()
    frame["Label"] = frame["Label"].str.replace(
        r"^WEB ATTACK.*?(BRUTE FORCE|XSS|SQL INJECTION)$", r"WEB ATTACK - \1", regex=True,
    )
    numeric = FEATURES + [RULE]
    frame[numeric] = frame[numeric].apply(pd.to_numeric, errors="coerce")
    valid = np.isfinite(frame[numeric]).all(axis=1) & frame[numeric].ge(0).all(axis=1)
    valid &= frame["Label"].notna() & frame["Label"].ne("")
    filtered = frame.loc[valid].copy()
    clean = filtered.reset_index(drop=True)
    clean["Target"] = clean["Label"].ne("BENIGN").astype("int8")
    repeated_features = clean.duplicated(FEATURES).sum()
    conflicting = clean.groupby(FEATURES, sort=False)["Target"].transform("nunique").gt(1)
    audit = {
        "original": len(frame),
        "invalidos_descartados": int((~valid).sum()),
        "filas_con_grupo_ambiguo_conservadas": int(conflicting.sum()),
        "repeticiones_de_predictores_conservadas": int(repeated_features),
        "validos": len(clean),
    }
    if len(clean) > MAX_ROWS:
        clean, _ = train_test_split(
            clean, train_size=MAX_ROWS, random_state=RANDOM_STATE, stratify=clean["Label"],
        )
    audit["muestra"] = len(clean)
    return clean.reset_index(drop=True), audit


def grouped_folds(frame, n_splits):
    groups = pd.util.hash_pandas_object(frame[FEATURES] + 0.0, index=False)
    splitter = StratifiedGroupKFold(n_splits, shuffle=True, random_state=RANDOM_STATE)
    folds = list(splitter.split(frame, frame["Target"], groups))
    for fit, holdout in folds:
        assert set(groups.iloc[fit]).isdisjoint(groups.iloc[holdout])
    return folds


def partition(frame):
    train, test = grouped_folds(frame, 5)[0]
    return frame.iloc[train].copy(), frame.iloc[test].copy()


def evaluate(target, classification, scores=None):
    tn, fp, fn, tp = confusion_matrix(target, classification, labels=[0, 1]).ravel()
    total = tn + fp + fn + tp
    result = {
        "VP": int(tp), "FP": int(fp), "FN": int(fn), "VN": int(tn),
        "recall": tp / (tp + fn) if tp + fn else np.nan,
        "FPR": fp / (fp + tn) if fp + tn else np.nan,
        "precision": tp / (tp + fp) if tp + fp else np.nan,
        "F1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0,
        "coste_por_1000": 1000 * (FP_COST * fp + FN_COST * fn) / total,
    }
    if scores is not None:
        result["AP"] = average_precision_score(target, scores)
        result["ROC_AUC"] = roc_auc_score(target, scores)
    return result
