"""Local demo for defensive SOC triage using flow aggregates."""
from contextlib import asynccontextmanager
from hmac import compare_digest
import os

import pandas as pd
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from .serving import load, predict


class Flow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    duration: float = Field(alias="Flow Duration", ge=0, allow_inf_nan=False)
    packets: int = Field(alias="Total Fwd Packets", ge=0, strict=True)
    byte_rate: float = Field(alias="Flow Bytes/s", ge=0, allow_inf_nan=False)
    backwards_std: float = Field(alias="Bwd Packet Length Std", ge=0, allow_inf_nan=False)


@asynccontextmanager
async def lifespan(app):
    app.state.model, app.state.card = load()
    yield


app = FastAPI(title="Puntuación de flujos para triaje SOC", lifespan=lifespan)


@app.post("/predict")
def score(flow: Flow, request: Request, x_api_key: str = Header(default="")):
    secret = os.environ.get("SOC_API_KEY", "")
    if not secret or not compare_digest(x_api_key.encode(), secret.encode()):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    result = predict(
        pd.DataFrame([flow.model_dump(by_alias=True)]), request.app.state.model, request.app.state.card,
    )
    return {"score": float(result.at[0, "score"]), "alerta": int(result.at[0, "alerta"])}
