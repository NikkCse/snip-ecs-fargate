"""Snip - a tiny URL shortener.
Locally it uses SQLite. On AWS it uses PostgreSQL (RDS) when DB_HOST is set."""
import os
import secrets
import sqlite3
import string

from flask import Flask, abort, redirect, render_template, request

app = Flask(__name__)
ALPHABET = string.ascii_letters + string.digits
USE_POSTGRES = bool(os.environ.get("DB_HOST"))


def get_db():
    if USE_POSTGRES:
        import psycopg
        return psycopg.connect(
            host=os.environ["DB_HOST"],
            dbname=os.environ.get("DB_NAME", "snip"),
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=5,
        )
    return sqlite3.connect(os.environ.get("SQLITE_PATH", "snip.db"))


PH = "%s" if USE_POSTGRES else "?"  # SQL placeholder differs between the two databases


def init_db():
    with get_db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS links (
                            code TEXT PRIMARY KEY,
                            url  TEXT NOT NULL,
                            hits INTEGER NOT NULL DEFAULT 0)""")


@app.get("/health")
def health():
    return {"status": "ok"}  # the load balancer calls this to check the container is alive


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/shorten")
def shorten():
    url = request.form.get("url", "").strip()
    if not url.startswith(("http://", "https://")) or len(url) > 2000:
        return render_template("index.html", error="Enter a full URL starting with http:// or https://"), 400
    code = "".join(secrets.choice(ALPHABET) for _ in range(6))
    with get_db() as conn:
        conn.execute(f"INSERT INTO links (code, url) VALUES ({PH}, {PH})", (code, url))
    short = request.host_url + code
    return render_template("index.html", short=short, url=url)


@app.get("/<code>")
def follow(code):
    with get_db() as conn:
        row = conn.execute(f"SELECT url FROM links WHERE code = {PH}", (code,)).fetchone()
        if not row:
            abort(404)
        conn.execute(f"UPDATE links SET hits = hits + 1 WHERE code = {PH}", (code,))
    return redirect(row[0], code=302)


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
