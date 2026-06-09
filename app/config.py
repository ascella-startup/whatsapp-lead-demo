"""
config.py - todas as variaveis de ambiente num lugar so.
Le o .env (na raiz do projeto). Nunca coloque segredos no codigo.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# --- Anthropic (o cerebro do agente) ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODELO = os.getenv("MODELO", "claude-haiku-4-5-20251001")

# --- WhatsApp Cloud API (Meta) ---
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "aurora-verifica-123")
GRAPH_VERSION = os.getenv("GRAPH_VERSION", "v21.0")

# --- Banco de dados ---
# DATABASE_URL vazio  -> usa SQLite local (seu PC, desenvolvimento)
# DATABASE_URL setado -> usa Postgres/Supabase (producao, deploy)
#   ex.: postgresql://usuario:senha@host:5432/postgres
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
USANDO_POSTGRES = bool(DATABASE_URL)

# --- Caminhos dos dados (SQLite local + catalogo read-only) ---
DADOS = RAIZ / "dados"
DB_APP = DADOS / "app.db"          # conversas, mensagens, leads (so SQLite local)
DB_MEMORIA = DADOS / "memoria.db"  # memoria do agente (so SQLite local)
DB_IMOVEIS = DADOS / "imoveis.db"  # catalogo read-only (fica em SQLite sempre)
FAQ = DADOS / "faq_imobiliaria.txt"


def faltando():
    """Variaveis essenciais nao configuradas."""
    falta = []
    if not ANTHROPIC_API_KEY:
        falta.append("ANTHROPIC_API_KEY")
    if not WHATSAPP_TOKEN:
        falta.append("WHATSAPP_TOKEN")
    if not WHATSAPP_PHONE_ID:
        falta.append("WHATSAPP_PHONE_ID")
    return falta
