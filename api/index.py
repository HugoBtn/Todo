from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


class TodoCreate(BaseModel):
    text: str

class TodoUpdate(BaseModel):
    done: bool


@app.get("/api/todos")
def list_todos():
    db = get_db()
    res = db.table("todos").select("id, text, done").order("created_at", desc=True).execute()
    return res.data


@app.post("/api/todos", status_code=201)
def create_todo(todo: TodoCreate):
    db = get_db()
    res = db.table("todos").insert({"text": todo.text}).execute()
    return res.data[0]


@app.patch("/api/todos/{todo_id}")
def update_todo(todo_id: int, update: TodoUpdate):
    db = get_db()
    res = db.table("todos").update({"done": update.done}).eq("id", todo_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}


@app.delete("/api/todos/{todo_id}")
def delete_todo(todo_id: int):
    db = get_db()
    res = db.table("todos").delete().eq("id", todo_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True}