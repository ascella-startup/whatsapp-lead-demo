"""
main.py — o servidor (FastAPI) que amarra tudo.

Rotas:
  GET  /                       -> painel do corretor (HTML)
  GET  /webhook                -> verificacao do Meta (hub.challenge)
  POST /webhook                -> recebe mensagens do WhatsApp
  POST /api/simular            -> simula um cliente (testar SEM WhatsApp)
  GET  /api/conversas          -> lista de conversas
  GET  /api/conversa/{tel}     -> mensagens de uma conversa
  GET  /api/leads              -> leads (com ?status=pendente opcional)
  POST /api/leads/{id}/decidir -> aprovar/recusar um lead (retoma o agente)

Fluxo do human-in-the-loop:
  cliente manda msg -> agente roda -> se quer salvar lead, PAUSA (interrupt)
  -> backend cria lead 'pendente' e avisa o cliente que vai confirmar
  -> corretor aprova no painel -> backend RETOMA o agente -> resposta final
     vai pro cliente, lead vira 'aprovado'.
"""
from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, PlainTextResponse, JSONResponse
from pathlib import Path

from . import config, db, whatsapp, agente

app = FastAPI(title="Imobiliaria Aurora - Atendente WhatsApp")
db.init()

PAINEL = (Path(__file__).parent / "static" / "painel.html").read_text(encoding="utf-8")


# tratar uma mensagem e aplicar o resultado do agente
def _enviar_canal(telefone: str, texto: str):
    """Manda a mensagem pelo canal certo. Simulador nao chama o Meta."""
    conv = db.conversa(telefone)
    if conv and conv.get("canal") == "whatsapp":
        whatsapp.enviar_texto(telefone, texto)


def _aplicar(telefone: str, resultado: dict):
    if resultado["tipo"] == "aprovacao":
        lead = resultado["lead"]
        lead_id = db.criar_lead_pendente(
            telefone, lead.get("nome", ""), lead.get("telefone", ""), lead.get("interesse", "")
        )
        aviso = ("Ja te registrei como interessado e estou confirmando com a "
                 "equipe - assim que aprovarem, te aviso por aqui!")
        db.add_mensagem(telefone, "sistema", "lead #%d aguardando aprovacao do corretor" % lead_id)
        db.add_mensagem(telefone, "agente", aviso)
        _enviar_canal(telefone, aviso)
    else:
        msg = resultado["texto"]
        db.add_mensagem(telefone, "agente", msg)
        _enviar_canal(telefone, msg)


def tratar_mensagem(telefone: str, nome: str, texto: str, canal: str = "whatsapp"):
    db.garantir_conversa(telefone, nome, canal)
    db.add_mensagem(telefone, "cliente", texto)
    resultado = agente.processar(telefone, texto)
    _aplicar(telefone, resultado)


# WEBHOOK DO WHATSAPP
@app.get("/webhook")
def verificar(request: Request):
    """O Meta chama isso uma vez pra confirmar que o webhook e seu."""
    params = request.query_params
    if params.get("hub.mode") == "subscribe" and params.get("hub.verify_token") == config.VERIFY_TOKEN:
        return PlainTextResponse(params.get("hub.challenge", ""))
    return PlainTextResponse("token invalido", status_code=403)


@app.post("/webhook")
async def receber(request: Request, bg: BackgroundTasks):
    """Recebe mensagens. Responde 200 na hora e processa em background."""
    payload = await request.json()
    for m in whatsapp.parse_entrada(payload):
        bg.add_task(tratar_mensagem, m["telefone"], m["nome"], m["texto"], "whatsapp")
    return JSONResponse({"status": "ok"})


# SIMULADOR - testar o fluxo inteiro SEM WhatsApp configurado
@app.post("/api/simular")
async def simular(request: Request):
    body = await request.json()
    telefone = body.get("telefone", "5591988887777")
    nome = body.get("nome", "Cliente Teste")
    texto = body.get("texto", "")
    tratar_mensagem(telefone, nome, texto, canal="simulador")
    return {"ok": True, "mensagens": db.mensagens(telefone)}


# API DO PAINEL
@app.get("/api/conversas")
def api_conversas():
    return db.listar_conversas()


@app.get("/api/conversa/{telefone}")
def api_conversa(telefone: str):
    return {"telefone": telefone, "mensagens": db.mensagens(telefone)}


@app.get("/api/leads")
def api_leads(status: str = None):
    return db.listar_leads(status)


@app.post("/api/leads/{lead_id}/decidir")
async def api_decidir(lead_id: int, request: Request):
    body = await request.json()
    aprovado = bool(body.get("aprovado"))
    info = db.lead(lead_id)
    if not info or info["status"] != "pendente":
        return JSONResponse({"erro": "lead inexistente ou ja decidido"}, status_code=400)
    db.decidir_lead(lead_id, aprovado)
    resultado = agente.retomar(info["telefone"], aprovado)
    _aplicar(info["telefone"], resultado)
    return {"ok": True, "aprovado": aprovado}


# PAINEL (HTML)
@app.get("/", response_class=HTMLResponse)
def painel():
    return PAINEL
