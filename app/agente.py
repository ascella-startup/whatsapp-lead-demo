"""
agente.py — monta o agente LangGraph e expõe duas funções pro backend:

  processar(telefone, texto)  -> roda o agente com a mensagem do cliente.
        Retorna um dict:
          {"tipo": "resposta", "texto": "..."}            -> responder o cliente
          {"tipo": "aprovacao", "lead": {...}}            -> PAUSOU pedindo OK

  retomar(telefone, aprovado) -> continua o agente depois da decisão do corretor.
        Retorna {"tipo": "resposta", "texto": "..."}

A memória é por TELEFONE (thread_id = telefone). Cada cliente tem o próprio
fio de conversa, persistido em memoria.db — sobrevive a reiniciar o servidor.
"""
import sqlite3
from langchain_anthropic import ChatAnthropic
from langchain.agents import create_agent
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from . import config
from .ferramentas import TODAS, SYSTEM

# Conexão única de memória (check_same_thread=False -> ok com FastAPI/threads)
_conn = sqlite3.connect(config.DB_MEMORIA, check_same_thread=False)
_memoria = SqliteSaver(_conn)
_memoria.setup()

_modelo = ChatAnthropic(model=config.MODELO, max_tokens=700, api_key=config.ANTHROPIC_API_KEY)
_agente = create_agent(_modelo, tools=TODAS, system_prompt=SYSTEM, checkpointer=_memoria)


def _texto_final(resultado) -> str:
    return resultado["messages"][-1].content


def _interpretar(resultado, telefone):
    """Traduz o resultado bruto do agente em algo que o backend entende."""
    if "__interrupt__" in resultado:
        pedido = resultado["__interrupt__"][0].value  # payload do salvar_lead
        return {"tipo": "aprovacao", "lead": pedido}
    return {"tipo": "resposta", "texto": _texto_final(resultado)}


def processar(telefone: str, texto: str) -> dict:
    config_t = {"configurable": {"thread_id": telefone}}
    resultado = _agente.invoke({"messages": [{"role": "user", "content": texto}]}, config_t)
    return _interpretar(resultado, telefone)


def retomar(telefone: str, aprovado: bool) -> dict:
    config_t = {"configurable": {"thread_id": telefone}}
    resposta = "s" if aprovado else "n"
    resultado = _agente.invoke(Command(resume=resposta), config_t)
    # Depois de retomar, pode (raramente) pausar de novo; tratamos como resposta.
    return _interpretar(resultado, telefone)
