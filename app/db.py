"""
db.py - banco da APLICACAO (conversas, mensagens, leads).

Funciona com DOIS bancos, escolhido pelo config.DATABASE_URL:
  - vazio   -> SQLite local (arquivo dados/app.db)  [seu PC]
  - setado  -> Postgres/Supabase                    [producao/deploy]

O codigo de cima (rotas, etc.) NAO muda: as mesmas funcoes valem pros dois.
A unica diferenca tecnica e o "dialeto" do SQL (placeholder e auto-incremento),
resolvido aqui embaixo com PH e SERIAL.
"""
from datetime import datetime
from . import config

if config.USANDO_POSTGRES:
    import psycopg
    from psycopg.rows import dict_row
    PH = "%s"                          # placeholder do Postgres
    SERIAL = "SERIAL PRIMARY KEY"      # auto-incremento do Postgres
else:
    import sqlite3
    PH = "?"                           # placeholder do SQLite
    SERIAL = "INTEGER PRIMARY KEY AUTOINCREMENT"


def _con():
    """Abre uma conexao no banco certo, sempre devolvendo linhas como dict."""
    if config.USANDO_POSTGRES:
        return psycopg.connect(config.DATABASE_URL, row_factory=dict_row)
    con = sqlite3.connect(config.DB_APP)
    con.row_factory = sqlite3.Row
    return con


def _agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _q(sql: str) -> str:
    """Troca o placeholder '?' do texto pelo do banco atual (%s no Postgres)."""
    return sql.replace("?", PH)


def init():
    """Cria as tabelas se nao existirem. Idempotente, roda nos dois bancos."""
    if not config.USANDO_POSTGRES:
        config.DADOS.mkdir(exist_ok=True)
    ddl = [
        """CREATE TABLE IF NOT EXISTS conversas (
            telefone   TEXT PRIMARY KEY,
            nome       TEXT,
            canal      TEXT,
            criado_em  TEXT,
            ultima_em  TEXT
        )""",
        """CREATE TABLE IF NOT EXISTS mensagens (
            id        %SERIAL%,
            telefone  TEXT,
            papel     TEXT,
            texto     TEXT,
            criado_em TEXT
        )""",
        """CREATE TABLE IF NOT EXISTS leads (
            id          %SERIAL%,
            telefone    TEXT,
            nome        TEXT,
            contato     TEXT,
            interesse   TEXT,
            status      TEXT,
            criado_em   TEXT,
            decidido_em TEXT
        )""",
    ]
    con = _con()
    cur = con.cursor()
    for stmt in ddl:
        cur.execute(stmt.replace("%SERIAL%", SERIAL))
    con.commit()
    con.close()


def _inserir_retornando_id(con, cur, sql: str, params) -> int:
    """INSERT que devolve o id novo (RETURNING no Postgres, lastrowid no SQLite)."""
    if config.USANDO_POSTGRES:
        cur.execute(_q(sql) + " RETURNING id", params)
        return cur.fetchone()["id"]
    cur.execute(_q(sql), params)
    return cur.lastrowid


# ---------------------------------------------------------------- conversas
def garantir_conversa(telefone: str, nome: str = "", canal: str = "whatsapp"):
    con = _con(); cur = con.cursor()
    cur.execute(_q("SELECT 1 FROM conversas WHERE telefone=?"), (telefone,))
    if cur.fetchone():
        cur.execute(_q("UPDATE conversas SET ultima_em=?, nome=COALESCE(NULLIF(?,''), nome) WHERE telefone=?"),
                    (_agora(), nome, telefone))
    else:
        cur.execute(_q("INSERT INTO conversas (telefone, nome, canal, criado_em, ultima_em) VALUES (?,?,?,?,?)"),
                    (telefone, nome, canal, _agora(), _agora()))
    con.commit(); con.close()


def conversa(telefone: str):
    con = _con(); cur = con.cursor()
    cur.execute(_q("SELECT * FROM conversas WHERE telefone=?"), (telefone,))
    linha = cur.fetchone(); con.close()
    return dict(linha) if linha else None


def listar_conversas():
    con = _con(); cur = con.cursor()
    cur.execute("SELECT telefone, nome, ultima_em FROM conversas ORDER BY ultima_em DESC")
    linhas = cur.fetchall(); con.close()
    return [dict(l) for l in linhas]


# ---------------------------------------------------------------- mensagens
def add_mensagem(telefone: str, papel: str, texto: str):
    con = _con(); cur = con.cursor()
    cur.execute(_q("INSERT INTO mensagens (telefone, papel, texto, criado_em) VALUES (?,?,?,?)"),
                (telefone, papel, texto, _agora()))
    con.commit(); con.close()


def mensagens(telefone: str):
    con = _con(); cur = con.cursor()
    cur.execute(_q("SELECT papel, texto, criado_em FROM mensagens WHERE telefone=? ORDER BY id"), (telefone,))
    linhas = cur.fetchall(); con.close()
    return [dict(l) for l in linhas]


# ---------------------------------------------------------------- leads
def criar_lead_pendente(telefone: str, nome: str, contato: str, interesse: str) -> int:
    con = _con(); cur = con.cursor()
    lead_id = _inserir_retornando_id(
        con, cur,
        "INSERT INTO leads (telefone, nome, contato, interesse, status, criado_em) "
        "VALUES (?,?,?,?, 'pendente', ?)",
        (telefone, nome, contato, interesse, _agora()),
    )
    con.commit(); con.close()
    return lead_id


def decidir_lead(lead_id: int, aprovado: bool):
    con = _con(); cur = con.cursor()
    cur.execute(_q("UPDATE leads SET status=?, decidido_em=? WHERE id=?"),
                ("aprovado" if aprovado else "recusado", _agora(), lead_id))
    con.commit(); con.close()


def lead(lead_id: int):
    con = _con(); cur = con.cursor()
    cur.execute(_q("SELECT * FROM leads WHERE id=?"), (lead_id,))
    linha = cur.fetchone(); con.close()
    return dict(linha) if linha else None


def listar_leads(status: str = None):
    con = _con(); cur = con.cursor()
    if status:
        cur.execute(_q("SELECT * FROM leads WHERE status=? ORDER BY id DESC"), (status,))
    else:
        cur.execute("SELECT * FROM leads ORDER BY id DESC")
    linhas = cur.fetchall(); con.close()
    return [dict(l) for l in linhas]
