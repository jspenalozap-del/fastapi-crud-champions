from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pathlib import Path
from typing import List, Optional
from uuid import uuid4
import json

app = FastAPI(title="CRUD con FastAPI + data.json")

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data.json"


class ChampionIn(BaseModel):
    Nombre: str = Field(..., min_length=1)
    Rol: str = Field(..., min_length=1)
    Dificultad: str = Field(..., min_length=1)
    Historia: str = Field(..., min_length=1)


class Champion(ChampionIn):
    id: str


def _read_data() -> List[dict]:
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")

    try:
        raw = DATA_FILE.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        if not isinstance(data, list):
            raise ValueError("data.json no contiene una lista")
        return data
    except Exception:
        # Si el JSON se dañó, es mejor fallar explícitamente:
        raise HTTPException(status_code=500, detail="No se pudo leer data.json (JSON inválido).")


def _write_data(items: List[dict]) -> None:
    # Escritura “atómica” simple: escribe a temp y reemplaza
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DATA_FILE)


@app.get("/")
def root():
    return {"status": "ok", "docs": "/docs"}


# 1) CREATE -> POST
@app.post("/champions", response_model=Champion, status_code=201)
def create_champion(payload: ChampionIn):
    items = _read_data()
    new_item = payload.model_dump()
    new_item["id"] = str(uuid4())
    items.append(new_item)
    _write_data(items)
    return new_item


# 2) READ -> GET (lista)
@app.get("/champions", response_model=List[Champion])
def list_champions():
    return _read_data()


# 2b) READ -> GET (uno por id)
@app.get("/champions/{champion_id}", response_model=Champion)
def get_champion(champion_id: str):
    items = _read_data()
    for it in items:
        if it.get("id") == champion_id:
            return it
    raise HTTPException(status_code=404, detail="No encontrado")


# 3) UPDATE -> PUT
@app.put("/champions/{champion_id}", response_model=Champion)
def update_champion(champion_id: str, payload: ChampionIn):
    items = _read_data()
    for i, it in enumerate(items):
        if it.get("id") == champion_id:
            updated = payload.model_dump()
            updated["id"] = champion_id
            items[i] = updated
            _write_data(items)
            return updated
    raise HTTPException(status_code=404, detail="No encontrado")


# 4) DELETE -> DELETE
@app.delete("/champions/{champion_id}", status_code=204)
def delete_champion(champion_id: str):
    items = _read_data()
    new_items = [it for it in items if it.get("id") != champion_id]
    if len(new_items) == len(items):
        raise HTTPException(status_code=404, detail="No encontrado")
    _write_data(new_items)
    return None