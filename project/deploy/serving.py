"""Single scoring path shared by batch and the API."""
import argparse
import json
import warnings
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

DEPLOY = Path(__file__).resolve().parent


def load():
    card = json.loads((DEPLOY / "model_card.json").read_text(encoding="utf-8"))
    for package, recorded in card["versions"].items():
        if version(package) != recorded:
            warnings.warn(f"{package}: se esperaba {recorded}, instalado {version(package)}")
    return joblib.load(DEPLOY.parent / "model.joblib"), card


def predict(frame, model, card):
    columns = card["features"]
    if set(frame.columns) != set(columns):
        raise ValueError(f"Se requieren exactamente estas columnas: {columns}")
    inputs = frame[columns].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(inputs.to_numpy()).all() or inputs.lt(0).any().any():
        raise ValueError("Las entradas deben ser finitas y no negativas")
    count = inputs["Total Fwd Packets"]
    if count.mod(1).ne(0).any():
        raise ValueError("Total Fwd Packets debe ser entero")
    score = model.predict_proba(inputs)[:, 1]
    return pd.DataFrame({
        "score": score,
        "alerta": (score >= card["threshold"]).astype(int),
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    model, card = load()
    result = predict(pd.read_csv(args.input), model, card)
    result.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
