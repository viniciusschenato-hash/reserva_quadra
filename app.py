"""Sistema de Reserva de Quadra Esportiva - Projeto Integrado.

Para rodar:  pip install -r requirements.txt   e depois   python app.py
Acesse http://127.0.0.1:5000  (login: atendente / senha: quadra123)
"""
import os
import re
import sqlite3
from datetime import date, datetime
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

import regras
from db import close_db, get_db, init_db

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "troque-esta-chave")
app.config["DATABASE"] = os.environ.get(
    "DATABASE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "reservas.db"))
app.teardown_appcontext(close_db)

DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo"]


@app.template_filter("moeda")
def moeda(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@app.template_filter("telefone")
def formatar_telefone(t):
    t = str(t)
    if len(t) == 11:
        return f"({t[:2]}) {t[2:7]}-{t[7:]}"
    if len(t) == 10:
        return f"({t[:2]}) {t[2:6]}-{t[6:]}"
    return t


@app.template_filter("data_br")
def data_br(texto):
    d = date.fromisoformat(texto)
    return f"{d.strftime('%d/%m/%Y')} ({DIAS[d.weekday()]})"


def login_obrigatorio(view):          # RNF02
    @wraps(view)
    def interna(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return interna


def data_da_requisicao():
    texto = request.values.get("data") or date.today().isoformat()
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return date.today()


# ---------- login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = get_db().execute("SELECT * FROM usuario WHERE login = ?",
                                   (request.form.get("login", "").strip(),)).fetchone()
        if usuario and check_password_hash(usuario["senha_hash"], request.form.get("senha", "")):
            session["usuario_id"] = usuario["id"]
            session["usuario_nome"] = usuario["nome"]
            return redirect(url_for("disponibilidade"))
        flash("Usuário ou senha incorretos.", "erro")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_obrigatorio
def inicio():
    return redirect(url_for("disponibilidade"))


# ---------- funcionalidade 1: cadastro de cliente
@app.route("/clientes", methods=["GET", "POST"])
@login_obrigatorio
def clientes():
    db = get_db()
    dados = {"nome": "", "telefone": "", "endereco": ""}
    if request.method == "POST":
        dados = {c: request.form.get(c, "").strip() for c in dados}
        telefone = re.sub(r"\D", "", dados["telefone"])
        erros = []
        if not dados["nome"]:
            erros.append("Informe o nome completo.")
        if len(telefone) not in (10, 11):
            erros.append("Informe um telefone com DDD (10 ou 11 dígitos).")
        if not dados["endereco"]:
            erros.append("Informe o endereço.")
        if not erros:
            try:
                db.execute("INSERT INTO cliente (nome, telefone, endereco) VALUES (?, ?, ?)",
                           (dados["nome"], telefone, dados["endereco"]))
                db.commit()
                flash(f"Cliente {dados['nome']} cadastrado com sucesso.", "ok")
                destino = request.form.get("voltar_para")
                if destino and destino.startswith("/"):
                    return redirect(destino)
                return redirect(url_for("clientes"))
            except sqlite3.IntegrityError:                     # RF02
                erros.append("Já existe um cliente cadastrado com esse telefone.")
        for e in erros:
            flash(e, "erro")
    busca = request.args.get("busca", "").strip()
    lista = db.execute("SELECT * FROM cliente WHERE nome LIKE ? OR telefone LIKE ? ORDER BY nome",
                       (f"%{busca}%", f"%{busca}%")).fetchall()
    return render_template("clientes.html", clientes=lista, dados=dados, busca=busca,
                           voltar_para=request.args.get("voltar_para", ""))


# ---------- consulta ao banco: disponibilidade
def inicios_ocupados(db, quadra_id, dia):
    linhas = db.execute(
        "SELECT hora_inicio FROM reserva"
        " WHERE quadra_id = ? AND data = ? AND status <> 'CANCELADA'",
        (quadra_id, dia.isoformat())).fetchall()
    return [l["hora_inicio"] for l in linhas]


@app.route("/disponibilidade")
@login_obrigatorio
def disponibilidade():                                              # RF03
    db = get_db()
    dia = data_da_requisicao()
    quadras = db.execute("SELECT * FROM quadra ORDER BY id").fetchall()
    grade = []
    for q in quadras:
        livres = regras.horarios_livres(inicios_ocupados(db, q["id"], dia))
        grade.append({"quadra": q, "livres": livres})
    precos = {h: regras.calcular_valor(dia, h) for h in regras.horarios_possiveis()}
    return render_template("disponibilidade.html", dia=dia.isoformat(), grade=grade,
                           horas=regras.horarios_possiveis(), precos=precos,
                           nome_dia=DIAS[dia.weekday()])


# ---------- funcionalidade 2: reserva de quadra
@app.route("/reservas/nova", methods=["GET", "POST"])
@login_obrigatorio
def nova_reserva():                                                 # RF04, RF05, RF06
    db = get_db()
    dia = data_da_requisicao()
    quadra_id = request.values.get("quadra_id", type=int)
    hora = request.values.get("hora", type=int)
    quadra = db.execute("SELECT * FROM quadra WHERE id = ?", (quadra_id,)).fetchone()
    if quadra is None or hora not in regras.horarios_possiveis():
        flash("Escolha uma quadra e um horário válidos.", "erro")
        return redirect(url_for("disponibilidade", data=dia.isoformat()))

    valor = regras.calcular_valor(dia, hora)
    sinal = regras.calcular_sinal(valor)

    if request.method == "POST":
        cliente_id = request.form.get("cliente_id", type=int)
        sinal_pago = request.form.get("sinal_pago") == "on"
        agora = datetime.now()
        existe = cliente_id and db.execute("SELECT 1 FROM cliente WHERE id = ?",
                                           (cliente_id,)).fetchone()
        if not existe:                                                    # RN06
            flash("Selecione o locatário. Se ele ainda não tem cadastro, cadastre primeiro.", "erro")
        elif dia < agora.date() or (dia == agora.date() and hora < agora.hour):
            flash("Esse horário já passou.", "erro")
        else:
            try:
                cur = db.execute(
                    "INSERT INTO reserva (quadra_id, cliente_id, data, hora_inicio,"
                    " hora_fim, valor, sinal, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (quadra_id, cliente_id, dia.isoformat(), hora, hora + regras.DURACAO_HORAS,
                     valor, sinal, "CONFIRMADA" if sinal_pago else "PENDENTE"))
                # o locatário já entra como participante da própria reserva
                db.execute("INSERT INTO participante_reserva (reserva_id, cliente_id)"
                           " VALUES (?, ?)", (cur.lastrowid, cliente_id))
                db.commit()
                flash("Reserva registrada." + ("" if sinal_pago else
                      " Ela fica pendente até o sinal ser registrado."), "ok")
                return redirect(url_for("detalhe_reserva", reserva_id=cur.lastrowid))
            except sqlite3.IntegrityError as e:
                db.rollback()
                if "HORARIO_OCUPADO" in str(e):                     # RF05
                    flash("Esse horário já está ocupado nesta quadra. Escolha outro.", "erro")
                else:
                    raise
    lista = db.execute("SELECT id, nome, telefone FROM cliente ORDER BY nome").fetchall()
    return render_template("nova_reserva.html", quadra=quadra, dia=dia.isoformat(), hora=hora,
                           valor=valor, sinal=sinal, clientes=lista)


@app.route("/reservas")
@login_obrigatorio
def reservas_do_dia():                                              # RF10
    dia = data_da_requisicao()
    lista = get_db().execute(
        "SELECT r.*, q.nome AS quadra, c.nome AS locatario, c.telefone,"
        " (SELECT COUNT(*) FROM participante_reserva p WHERE p.reserva_id = r.id) AS participantes"
        " FROM reserva r JOIN quadra q ON q.id = r.quadra_id JOIN cliente c ON c.id = r.cliente_id"
        " WHERE r.data = ? ORDER BY r.quadra_id, r.hora_inicio", (dia.isoformat(),)).fetchall()
    return render_template("reservas.html", reservas=lista, dia=dia.isoformat())


def buscar_reserva(db, reserva_id):
    return db.execute(
        "SELECT r.*, q.nome AS quadra, c.nome AS locatario FROM reserva r"
        " JOIN quadra q ON q.id = r.quadra_id JOIN cliente c ON c.id = r.cliente_id WHERE r.id = ?",
        (reserva_id,)).fetchone()


@app.route("/reservas/<int:reserva_id>", methods=["GET", "POST"])
@login_obrigatorio
def detalhe_reserva(reserva_id):                                    # RF07, RF08
    db = get_db()
    reserva = buscar_reserva(db, reserva_id)
    if reserva is None:
        flash("Reserva não encontrada.", "erro")
        return redirect(url_for("reservas_do_dia"))
    if request.method == "POST":
        acao = request.form.get("acao")
        cliente_id = request.form.get("cliente_id", type=int)
        if reserva["status"] == "CANCELADA":
            flash("Esta reserva está cancelada.", "erro")
        elif acao == "adicionar" and cliente_id:
            try:
                db.execute("INSERT INTO participante_reserva (reserva_id, cliente_id) VALUES (?, ?)",
                           (reserva_id, cliente_id))
                db.commit()
                flash("Participante incluído na reserva.", "ok")
            except sqlite3.IntegrityError:
                flash("Essa pessoa já está na lista.", "erro")
        elif acao == "presenca" and cliente_id:
            db.execute("UPDATE participante_reserva SET presente = 1 - presente"
                       " WHERE reserva_id = ? AND cliente_id = ?", (reserva_id, cliente_id))
            db.commit()
        return redirect(url_for("detalhe_reserva", reserva_id=reserva_id))
    participantes = db.execute(
        "SELECT c.id, c.nome, c.telefone, p.presente FROM participante_reserva p"
        " JOIN cliente c ON c.id = p.cliente_id WHERE p.reserva_id = ? ORDER BY c.nome",
        (reserva_id,)).fetchall()
    fora = db.execute(
        "SELECT id, nome, telefone FROM cliente WHERE id NOT IN"
        " (SELECT cliente_id FROM participante_reserva WHERE reserva_id = ?) ORDER BY nome",
        (reserva_id,)).fetchall()
    return render_template("detalhe_reserva.html", r=reserva, participantes=participantes, fora=fora)


@app.route("/reservas/<int:reserva_id>/sinal", methods=["POST"])
@login_obrigatorio
def registrar_sinal(reserva_id):                                    # RF06 / RN09
    db = get_db()
    db.execute("UPDATE reserva SET status = 'CONFIRMADA' WHERE id = ? AND status = 'PENDENTE'", (reserva_id,))
    db.commit()
    flash("Sinal registrado. Reserva confirmada.", "ok")
    return redirect(request.referrer or url_for("reservas_do_dia"))


@app.route("/reservas/<int:reserva_id>/cancelar", methods=["POST"])
@login_obrigatorio
def cancelar_reserva(reserva_id):                                   # RF09 / RN10
    db = get_db()
    db.execute("UPDATE reserva SET status = 'CANCELADA' WHERE id = ?", (reserva_id,))
    db.commit()
    flash("Reserva cancelada. O sinal fica retido e o horário voltou a ficar livre.", "ok")
    return redirect(request.referrer or url_for("reservas_do_dia"))


init_db(app.config["DATABASE"])

if __name__ == "__main__":
    app.run(debug=True)
