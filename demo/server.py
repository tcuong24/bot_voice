"""Server demo để chia sẻ tạm qua ngrok: chỉ phát file tĩnh và lưu lượt bình chọn giọng theo tên người chọn.

Chạy:  .venv\\Scripts\\python.exe demo\\server.py
"""
import json
import threading
import uuid
from pathlib import Path
from typing import Dict

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

DEMO_DIR = Path(__file__).resolve().parent
STATIC_DIR = DEMO_DIR / "static"
VOTES_FILE = DEMO_DIR / "votes.json"
PORT = 8770

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = threading.Lock()


TOKEN_PATTERN = r"^[A-Za-z0-9-]{8,64}$"


class Register(BaseModel):
    voter: str = Field(pattern=TOKEN_PATTERN)
    name: str = Field(max_length=40)


class Choice(BaseModel):
    voter: str = Field(pattern=TOKEN_PATTERN)
    voice_id: str
    selected: bool


# votes.json: {mã người dùng: {"name", "ip", "tokens": [mã trên từng trình duyệt], "choices": [giọng]}}
def load_users() -> Dict[str, dict]:
    try:
        return json.loads(VOTES_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def save_users(users: Dict[str, dict]) -> None:
    VOTES_FILE.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")


def find_by_token(users: Dict[str, dict], token: str):
    return next((u for u in users.values() if token in u["tokens"]), None)


def summary(users: Dict[str, dict], token: str):
    names: Dict[str, list] = {}
    for user in users.values():
        for voice_id in user["choices"]:
            names.setdefault(voice_id, []).append(user["name"])
    me = find_by_token(users, token)
    return {
        "names": names,
        "voters": sum(1 for u in users.values() if u["choices"]),
        "name": me["name"] if me else "",
        "mine": me["choices"] if me else [],
    }


@app.get("/api/votes")
def get_votes(voter: str = Query(pattern=TOKEN_PATTERN)):
    with lock:
        return summary(load_users(), voter)


@app.post("/api/register")
def register(body: Register, request: Request):
    name = " ".join(body.name.split())
    if not name:
        raise HTTPException(status_code=422, detail="Chưa nhập tên.")
    ip = request.client.host

    with lock:
        users = load_users()
        user = find_by_token(users, body.voter)
        if user:
            user["name"] = name
        else:
            # Đổi trình duyệt trên cùng mạng mà nhập đúng tên cũ thì vẫn là một người
            user = next(
                (u for u in users.values() if u["ip"] == ip and u["name"].casefold() == name.casefold()),
                None,
            )
            if user:
                user["tokens"].append(body.voter)
            else:
                users[uuid.uuid4().hex] = {"name": name, "ip": ip, "tokens": [body.voter], "choices": []}
        save_users(users)
        return summary(users, body.voter)


@app.post("/api/votes")
def set_vote(choice: Choice):
    manifest = json.loads((STATIC_DIR / "voices.json").read_text(encoding="utf-8"))
    if choice.voice_id not in {v["id"] for v in manifest["voices"]}:
        raise HTTPException(status_code=404, detail="Không có giọng này.")

    with lock:
        users = load_users()
        user = find_by_token(users, choice.voter)
        if not user:
            raise HTTPException(status_code=403, detail="Cần nhập tên trước khi chọn.")
        user["choices"] = [v for v in user["choices"] if v != choice.voice_id]
        if choice.selected:
            user["choices"].append(choice.voice_id)
        save_users(users)
        return summary(users, choice.voter)


app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT)
