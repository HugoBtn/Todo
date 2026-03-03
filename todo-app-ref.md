# Todo App — Guide de référence (Vercel + FastAPI + Supabase)

## Stack

| Couche     | Technologie                              | Pourquoi                              |
|------------|------------------------------------------|---------------------------------------|
| Backend    | **FastAPI** (Python)                     | Simple, async, génère OpenAPI auto    |
| DB         | **Supabase** (PostgreSQL, gratuit)       | SDK Python simple, pas de serveur     |
| Frontend   | HTML/CSS/JS vanilla (fourni ici)         | Aucune dépendance, léger              |
| Hosting    | **Vercel**                               | Gratuit, déploiement git automatique  |

---

## Structure du projet

```
my-todo/
├── api/
│   └── index.py          ← Ton app FastAPI (entry point Vercel)
├── public/
│   └── index.html        ← Frontend (copie-colle depuis ce doc)
├── requirements.txt
└── vercel.json
```

---

## 1. Supabase — Setup

1. Va sur [supabase.com](https://supabase.com) → nouveau projet
2. Dans **SQL Editor**, run ce SQL une seule fois :

```sql
CREATE TABLE todos (
    id BIGSERIAL PRIMARY KEY,
    text TEXT NOT NULL,
    done BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

3. Dans **Project Settings > API**, copie :
   - `Project URL` → ce sera `SUPABASE_URL`
   - `service_role` secret key → ce sera `SUPABASE_KEY` (donne accès total, garde-la côté serveur uniquement)

---

## 2. Backend — `api/index.py`

```python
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
```

---

## 3. Frontend — `public/index.html`

```html
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Todo</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: system-ui, sans-serif; background: #f5f5f5; display: flex; justify-content: center; padding: 40px 16px; }
  .app { width: 100%; max-width: 480px; }
  h1 { font-size: 1.5rem; margin-bottom: 20px; color: #111; }
  .add-row { display: flex; gap: 8px; margin-bottom: 24px; }
  .add-row input { flex: 1; padding: 10px 14px; border: 1px solid #ddd; border-radius: 8px; font-size: 1rem; outline: none; }
  .add-row input:focus { border-color: #555; }
  .add-row button { padding: 10px 18px; background: #111; color: #fff; border: none; border-radius: 8px; cursor: pointer; font-size: 1rem; }
  .add-row button:hover { background: #333; }
  .todo-list { display: flex; flex-direction: column; gap: 8px; }
  .todo { display: flex; align-items: center; gap: 12px; background: #fff; padding: 12px 14px; border-radius: 10px; border: 1px solid #e8e8e8; }
  .todo input[type=checkbox] { width: 18px; height: 18px; cursor: pointer; accent-color: #111; flex-shrink: 0; }
  .todo span { flex: 1; font-size: 0.95rem; color: #222; transition: opacity .2s; }
  .todo.done span { text-decoration: line-through; opacity: 0.4; }
  .todo button { background: none; border: none; cursor: pointer; color: #bbb; font-size: 1.1rem; line-height: 1; padding: 2px 4px; border-radius: 4px; }
  .todo button:hover { color: #e33; background: #fff0f0; }
  .empty { text-align: center; color: #bbb; padding: 40px 0; font-size: 0.9rem; }
</style>
</head>
<body>
<div class="app">
  <h1>Mes tâches</h1>
  <div class="add-row">
    <input id="input" type="text" placeholder="Nouvelle tâche..." />
    <button onclick="addTodo()">Ajouter</button>
  </div>
  <div class="todo-list" id="list"></div>
  <p class="empty" id="empty" style="display:none">Aucune tâche. Bien joué !</p>
</div>

<script>
async function load() {
  const res = await fetch('/api/todos');
  render(await res.json());
}

function render(todos) {
  const list = document.getElementById('list');
  const empty = document.getElementById('empty');
  list.innerHTML = '';
  if (!todos.length) { empty.style.display = ''; return; }
  empty.style.display = 'none';
  todos.forEach(t => {
    const div = document.createElement('div');
    div.className = 'todo' + (t.done ? ' done' : '');
    div.innerHTML = `
      <input type="checkbox" ${t.done ? 'checked' : ''} onchange="toggle(${t.id}, this.checked)">
      <span>${escHtml(t.text)}</span>
      <button onclick="del(${t.id})" title="Supprimer">✕</button>
    `;
    list.appendChild(div);
  });
}

async function addTodo() {
  const input = document.getElementById('input');
  const text = input.value.trim();
  if (!text) return;
  await fetch('/api/todos', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({text}) });
  input.value = '';
  load();
}

async function toggle(id, done) {
  await fetch(`/api/todos/${id}`, { method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify({done}) });
  load();
}

async function del(id) {
  await fetch(`/api/todos/${id}`, { method: 'DELETE' });
  load();
}

function escHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

document.getElementById('input').addEventListener('keydown', e => { if (e.key === 'Enter') addTodo(); });
load();
</script>
</body>
</html>
```

---

## 4. `requirements.txt`

```
fastapi
supabase
```

---

## 5. `vercel.json`

```json
{
  "rewrites": [
    { "source": "/api/(.*)", "destination": "/api/index.py" },
    { "source": "/(.*)", "destination": "/public/index.html" }
  ]
}
```

---

## 6. Variables d'environnement Vercel

Dans **Vercel > Settings > Environment Variables**, ajoute :

| Nom             | Valeur                              |
|-----------------|-------------------------------------|
| `SUPABASE_URL`  | `https://xxxx.supabase.co`          |
| `SUPABASE_KEY`  | ta clé `service_role` (secrète)     |

---

## 7. Déploiement

**Via GitHub (recommandé) :**
1. Push ton projet sur un repo GitHub
2. [vercel.com](https://vercel.com) → Import → sélectionne le repo
3. Vercel détecte Python automatiquement
4. Ajoute les env vars (étape 6)
5. Deploy → chaque `git push` redéploie automatiquement

**Via CLI :**
```bash
npm i -g vercel
vercel login
vercel env add SUPABASE_URL
vercel env add SUPABASE_KEY
vercel --prod
```

---

## 8. Test local

```bash
pip install fastapi supabase uvicorn

export SUPABASE_URL="https://xxxx.supabase.co"
export SUPABASE_KEY="ta-service-role-key"

uvicorn api.index:app --reload
# API sur http://localhost:8000
# Ouvre public/index.html directement dans le navigateur
```

---

## Résumé des endpoints

| Méthode  | URL               | Corps JSON           | Action         |
|----------|-------------------|----------------------|----------------|
| GET      | `/api/todos`      | —                    | Liste tout     |
| POST     | `/api/todos`      | `{"text": "..."}`    | Crée une tâche |
| PATCH    | `/api/todos/{id}` | `{"done": true}`     | Coche/décoche  |
| DELETE   | `/api/todos/{id}` | —                    | Supprime       |
