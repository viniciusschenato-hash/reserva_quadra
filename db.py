import os
import sqlite3

from flask import g, current_app
from werkzeug.security import generate_password_hash

PASTA = os.path.dirname(os.path.abspath(__file__))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_erro=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(caminho):
    """Cria as tabelas (se ainda não existirem) e o usuário padrão do atendente."""
    con = sqlite3.connect(caminho)
    with open(os.path.join(PASTA, "schema.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    if con.execute("SELECT COUNT(*) FROM usuario").fetchone()[0] == 0:
        con.execute("INSERT INTO usuario (nome, login, senha_hash) VALUES (?, ?, ?)",
                    ("Atendente", "atendente", generate_password_hash("quadra123")))
    con.commit()
    con.close()
