"""
db.py — banco da APLICAÇÃO (separado da memória do agente).

Guarda o que o PAINEL DO CORRETOR precisa mostrar:
  • conversas   -> uma por cliente (telefone)
  • mensagens   -> histórico de quem falou o quê
  • leads       -> contatos capturados, com status pendente/aprovado/recusado

A memória do AGENTE (o estado da conversa pro LLM) fica em memoria.db,
gerenciada pelo LangGraph. Aqui é só o "espelho" legível pra humano.
"""
import sqlite3
from datetime import datetime
from . import config


def _con():
    con = sqlite3.connect(config.DB_APP, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def init():
    """Cria as tabelas se ainda não existirem. Idempotente."""
    config.DADOS.mkdir(exist_ok=True)
    con = _con()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS conversas (
            telefone     TEXT PRIMARY KEY,
            nome         TEXT,
            canal        TEXT,        -- 'whatsapp' | 'simulador'
            criado_em    TEXT,
            ultima_em    TEXT
        );
        CREATE TABLE IF NOT EXISTS mensagens (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            telefone  TEXT,
            papel     TEXT,          -- 'cliente' | 'agente' | 'sistema'
            texto     TEXT,
            criado_em TEXT
        );
        CREATE TABLE IF NOT EXISTS leads (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            telefone    TEXT,        -- telefone da CONVERSA (thread)
            nome        TEXT,
            contato     TEXT,        -- telefone informado pelo cliente
            interesse   TEXT,
            status      TEXT,        -- 'pendente' | 'aprovado' | 'recusado'
            criado_em   TEXT,
            decidido_em TEXT
        );
        """
    )
    con.commit()
    con.close()


def _agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- conversas
def garantir_conversa(telefone: str, nome: str = "", canal: str = "whatsapp"):
    con = _con()
    existe = con.execute("SELECT 1 FROM conversas WHERE telefone=?", (telefone,)).fetchone()
    if existe:
        con.execute("UPDATE conversas SET ultima_em=?, nome=COALESCE(NULLIF(?,''), nome) WHERE telefone=?",
                    (_agora(), nome, telefone))
    else:
        con.execute("INSERT INTO conversas (telefone, nome, canal, criado_em, ultima_em) VALUES (?,?,?,?,?)",
                    (telefone, nome, canal, _agora(), _agora()))
    con.commit()
    con.close()


def conversa(telefone: str):
    con = _con()
    linha = con.execute("SELECT * FROM conversas WHERE telefone=?", (telefone,)).fetchone()
    con.close()
    return dict(linha) if linha else None


def listar_conversas():
    con = _con()
    linhas = con.execute(
        "SELECT telefone, nome, ultima_em FROM conversas ORDER BY ultima_em DESC"
    ).fetchall()
    con.close()
    return [dict(l) for l in linhas]


# ---------------------------------------------------------------- mensagens
def add_mensagem(telefone: str, papel: str, texto: str):
    con = _con()
    con.execute("INSERT INTO mensagens (telefone, papel, texto, criado_em) VALUES (?,?,?,?)",
                (telefone, papel, texto, _agora()))
    con.commit()
    con.close()


def mensagens(telefone: str):
    con = _con()
    linhas = con.execute(
        "SELECT papel, texto, criado_em FROM mensagens WHERE telefone=? ORDER BY id", (telefone,)
    ).fetchall()
    con.close()
    return [dict(l) for l in linhas]


# ---------------------------------------------------------------- leads
def criar_lead_pendente(telefone: str, nome: str, contato: str, interesse: str) -> int:
    con = _con()
    cur = con.execute(
        "INSERT INTO leads (telefone, nome, contato, interesse, status, criado_em) "
        "VALUES (?,?,?,?, 'pendente', ?)",
        (telefone, nome, contato, interesse, _agora()),
    )
    con.commit()
    lead_id = cur.lastrowid
    con.close()
    return lead_id


def decidir_lead(lead_id: int, aprovado: bool):
    con = _con()
    con.execute("UPDATE leads SET status=?, decidido_em=? WHERE id=?",
                ("aprovado" if aprovado else "recusado", _agora(), lead_id))
    con.commit()
    con.close()


def lead(lead_id: int):
    con = _con()
    linha = con.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    con.close()
    return dict(linha) if linha else None


def listar_leads(status: str = None):
    con = _con()
    if status:
        linhas = con.execute("SELECT * FROM leads WHERE status=? ORDER BY id DESC", (status,)).fetchall()
    else:
        linhas = con.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()
    con.close()
    return [dict(l) for l in linhas]
