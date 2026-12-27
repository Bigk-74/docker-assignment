import os
import time
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, redirect, render_template_string, request, url_for, jsonify

app = Flask(__name__)

# Connection settings come from environment variables (injected by Docker Compose).
# Notice DB_HOST defaults to "db" — the Compose service name (Docker internal DNS).
DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "tasks_db")
DB_USER = os.getenv("DB_USER", "devops")
DB_PASSWORD = os.getenv("DB_PASSWORD", "devops123")


def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        cursor_factory=RealDictCursor,
    )


def init_db(retries=10, delay=2):
    """Wait for PostgreSQL to be ready, then create the tasks table if needed."""
    for attempt in range(1, retries + 1):
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS tasks (
                            id SERIAL PRIMARY KEY,
                            title VARCHAR(200) NOT NULL,
                            done BOOLEAN NOT NULL DEFAULT FALSE,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                        """
                    )
                conn.commit()
            print("Database initialized successfully.")
            return
        except psycopg2.OperationalError as err:
            print(f"DB not ready yet (attempt {attempt}/{retries}): {err}")
            time.sleep(delay)
    raise RuntimeError("Could not connect to PostgreSQL after multiple attempts.")


TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DevOps Task Tracker</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0f172a;
      color: #e2e8f0;
      min-height: 100vh;
      display: flex;
      justify-content: center;
      padding: 40px 16px;
    }
    .container {
      width: 100%;
      max-width: 600px;
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 14px;
      padding: 28px;
      height: fit-content;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
    }
    h1 { font-size: 1.6rem; margin-bottom: 6px; color: #f8fafc; }
    .subtitle { font-size: 0.9rem; color: #94a3b8; margin-bottom: 18px; }
    .badge {
      display: inline-block;
      background: #0f766e;
      color: #ccfbf1;
      font-size: 0.75rem;
      padding: 3px 10px;
      border-radius: 999px;
      margin-bottom: 18px;
    }
    .stats {
      display: flex;
      gap: 10px;
      margin-bottom: 20px;
    }
    .stat {
      flex: 1;
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 10px;
      text-align: center;
    }
    .stat strong { display: block; font-size: 1.3rem; color: #38bdf8; }
    .stat span { font-size: 0.75rem; color: #94a3b8; }
    form.add-form { display: flex; gap: 8px; margin-bottom: 20px; }
    input[type="text"] {
      flex: 1;
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid #475569;
      background: #0f172a;
      color: #f8fafc;
      font-size: 0.95rem;
    }
    button {
      border: none;
      border-radius: 8px;
      padding: 10px 14px;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.85rem;
    }
    .btn-add { background: #2563eb; color: #fff; }
    .btn-add:hover { background: #1d4ed8; }
    .btn-toggle { background: #334155; color: #e2e8f0; padding: 6px 10px; }
    .btn-delete { background: #dc2626; color: #fff; padding: 6px 10px; }
    ul { list-style: none; display: flex; flex-direction: column; gap: 8px; }
    li {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 10px 12px;
    }
    .title { flex: 1; word-break: break-word; }
    .title.done { text-decoration: line-through; color: #64748b; }
    .actions { display: flex; gap: 6px; }
    .empty { text-align: center; color: #64748b; padding: 18px 0; font-size: 0.9rem; }
  </style>
</head>
<body>
  <div class="container">
    <h1>DevOps Task Tracker</h1>
    <p class="subtitle">Flask + PostgreSQL running in Docker containers</p>
    <div class="badge">Connected to DB host: {{ db_host }}</div>

    <div class="stats">
      <div class="stat"><strong>{{ total }}</strong><span>Total</span></div>
      <div class="stat"><strong>{{ completed }}</strong><span>Done</span></div>
      <div class="stat"><strong>{{ total - completed }}</strong><span>Pending</span></div>
    </div>

    <form class="add-form" action="{{ url_for('add_task') }}" method="POST">
      <input type="text" name="title" placeholder="Add a DevOps task..." maxlength="200" required />
      <button class="btn-add" type="submit">Add</button>
    </form>

    {% if tasks %}
      <ul>
        {% for task in tasks %}
          <li>
            <span class="title {% if task.done %}done{% endif %}">{{ task.title }}</span>
            <div class="actions">
              <form action="{{ url_for('toggle_task', task_id=task.id) }}" method="POST">
                <button class="btn-toggle" type="submit">
                  {{ "Undo" if task.done else "Done" }}
                </button>
              </form>
              <form action="{{ url_for('delete_task', task_id=task.id) }}" method="POST">
                <button class="btn-delete" type="submit">Delete</button>
              </form>
            </div>
          </li>
        {% endfor %}
      </ul>
    {% else %}
      <p class="empty">No tasks yet. Add one above — it persists in PostgreSQL!</p>
    {% endif %}
  </div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, title, done FROM tasks ORDER BY id DESC;")
            tasks = cur.fetchall()
    total = len(tasks)
    completed = sum(1 for t in tasks if t["done"])
    return render_template_string(
        TEMPLATE,
        tasks=tasks,
        total=total,
        completed=completed,
        db_host=DB_HOST,
    )


@app.route("/add", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    if title:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("INSERT INTO tasks (title) VALUES (%s);", (title,))
            conn.commit()
    return redirect(url_for("index"))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE tasks SET done = NOT done WHERE id = %s;", (task_id,))
        conn.commit()
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM tasks WHERE id = %s;", (task_id,))
        conn.commit()
    return redirect(url_for("index"))


@app.route("/health", methods=["GET"])
def health():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return jsonify({"status": "ok", "database": "connected", "db_host": DB_HOST}), 200
    except Exception as err:
        return jsonify({"status": "error", "error": str(err)}), 500


if __name__ == "__main__":
    init_db()
    # host="0.0.0.0" lets Docker forward traffic into the container.
    # (127.0.0.1 would only accept connections from inside the container itself.)
    app.run(host="0.0.0.0", port=5000)
