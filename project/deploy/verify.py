"""Prove batch/API parity with the notebook and check request rejection."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from .api import app

HERE = Path(__file__).resolve().parent


def main():
    key = secrets.token_urlsafe(24)
    os.environ["SOC_API_KEY"] = key
    inputs = pd.read_csv(HERE / "sample_requests.csv")
    expected = pd.read_csv(HERE / "notebook_predictions.csv")
    with tempfile.TemporaryDirectory() as temporary:
        result = Path(temporary) / "batch.csv"
        subprocess.run(
            [sys.executable, "-m", "deploy.serving", str(HERE / "sample_requests.csv"), str(result)],
            cwd=HERE.parent, check=True,
        )
        batch = pd.read_csv(result)
    np.testing.assert_allclose(batch.score, expected.score, rtol=0, atol=1e-14)
    np.testing.assert_array_equal(batch.alerta, expected.alerta)
    auth = {"x-api-key": key}
    records = inputs.to_dict(orient="records")
    with TestClient(app) as client:
        outputs = []
        for record in records:
            response = client.post("/predict", json=record, headers=auth)
            response.raise_for_status()
            outputs.append(response.json())
        response_table = pd.DataFrame(outputs)
        np.testing.assert_allclose(response_table.score, expected.score, rtol=0, atol=1e-14)
        np.testing.assert_array_equal(response_table.alerta, expected.alerta)
        valid = records[0]
        missing = {column: value for column, value in valid.items() if column != "Flow Duration"}
        cases = [
            ("Sin clave", valid, {}, 401),
            ("Clave incorrecta", valid, {"x-api-key": "invalid"}, 401),
            ("Duración ausente", missing, auth, 422),
            ("Paquetes negativos", {**valid, "Total Fwd Packets": -1}, auth, 422),
            ("Campo no previsto", {**valid, "campo_extra": 1}, auth, 422),
        ]
        codes = {}
        for description, payload, headers, expected_status in cases:
            response = client.post("/predict", json=payload, headers=headers)
            assert response.status_code == expected_status, (description, response.text)
            codes[description] = response.status_code
    proof = {
        "solicitudes_iguales": len(inputs),
        "discrepancia_maxima_lote": float(np.max(np.abs(batch.score - expected.score))),
        "discrepancia_maxima_api": float(np.max(np.abs(response_table.score - expected.score))),
        "rechazos": codes,
        "ejemplo_api": outputs[0],
    }
    (HERE / "verification.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False))
    print(json.dumps(proof, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
