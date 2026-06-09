"""
config.py — todas as variáveis de ambiente num lugar só.
Lê o .env (na raiz do projeto-imobiliaria). Nunca coloque segredos no código.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# .env fica na raiz do projeto (uma pasta acima de app/)
RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# --- Anthropic (o cérebro do agente) ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODELO = os.getenv("MODELO", "claude-haiku-4-5-20251001")

# --- WhatsApp Cloud API (Meta) ---
# Pegue esses 3 no painel Meta for Developers > seu app > WhatsApp > API Setup.
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")          # token de acesso (Bearer)
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "")    # Phone number ID (NÃO é o número)
# Você inventa esse valor e cola igual nos dois lados (Meta e aqui):
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "aurora-veroifica-123")
GRAPH_VERSION = os.getenv("GRAPH_VERSION", "v21.0")

# --- Caminhos dos dados ---
DADOS = RAIZ / "dados"
DB_APP = DADOS / "app.db"          # conversas, mensagens, leads
DB_MEMORIA = DADOS / "memoria.db"  # memória do agente (LangGraph)
DB_IMOVEIS = DADOS / "imoveis.db"  # catálogo de imóveis
FAQ = DADOS / "faq_imobiliaria.txt"


def faltando():
    """Retorna lista de variáveis essenciais que não foram configuradas."""
    falta = []
    if not ANTHROPIC_API_KEY:
        falta.append("ANTHROPIC_API_KEY")
    if not WHATSAPP_TOKEN:
        falta.append("WHATSAPP_TOKEN")
    if not WHATSAPP_PHONE_ID:
        falta.append("WHATSAPP_PHONE_ID")
    return falta
