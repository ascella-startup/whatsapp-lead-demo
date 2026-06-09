"""
agente.py - monta o agente LangGraph e expoe duas funcoes pro backend:

  processar(telefone, texto)  -> roda o agente com a mensagem do cliente.
        {"tipo": "resposta", "texto": "..."}   -> responder o cliente
        {"tipo": "aprovacao", "lead": {...}}   -> PAUSOU pedindo OK

  retomar(telefone, aprovado) -> continua depois da decisao do corretor.

A memoria e por TELEFONE (thread_id = telefone). O ONDE ela e gravada depende
do config.DATABASE_URL, igualzinho ao db.py:
  - vazio   -> SqliteSaver   (arquivo dados/memoria.db)   [seu PC]
  - setado  -> PostgresSaver  (Postgres/Supabase)         [producao]
Trocar o banco e trocar 1 peca; o agente em si e identico (licao do Dia 6).
"""
from langchain_anthropic import ChatAnthropic
from langchain.agents import create_agent
from langgraph.types import Command

from . import config
from .ferramentas import TODAS, SYSTEM


def _montar_memoria():
    """Devolve o checkpointer certo pro banco configurado."""
    if config.USANDO_POSTGRES:
        from psycopg import Connection
        from langgraph.checkpoint.postgres import PostgresSaver
        conn = Connection.connect(config.DATABASE_URL, autocommit=True, prepare_threshold=0)
        saver = PostgresSaver(conn)
        saver.setup()
        return saver
    import sqlite3
    from langgraph.checkpoint.sqlite import SqliteSaver
    conn = sqlite3.connect(config.DB_MEMORIA, check_same_thread=False)
    saver = SqliteSaver(conn)
    saver.setup()
    return saver


_memoria = _montar_memoria()
_modelo = ChatAnthropic(model=config.MODELO, max_tokens=700, api_key=config.ANTHROPIC_API_KEY)
_agente = create_agent(_modelo, tools=TODAS, system_prompt=SYSTEM, checkpointer=_memoria)


def _interpretar(resultado):
    """Traduz o resultado bruto do agente em algo que o backend entende."""
    if "__interrupt__" in resultado:
        pedido = resultado["__interrupt__"][0].value
        return {"tipo": "aprovacao", "lead": pedido}
    return {"tipo": "resposta", "texto": resultado["messages"][-1].content}


def processar(telefone: str, texto: str) -> dict:
    config_t = {"configurable": {"thread_id": telefone}}
    resultado = _agente.invoke({"messages": [{"role": "user", "content": texto}]}, config_t)
    return _interpretar(resultado)


def retomar(telefone: str, aprovado: bool) -> dict:
    config_t = {"configurable": {"thread_id": telefone}}
    resultado = _agente.invoke(Command(resume="s" if aprovado else "n"), config_t)
    return _interpretar(resultado)
