"""
whatsapp.py — fala com a WhatsApp Cloud API (Meta).

Duas direções:
  • RECEBER: o Meta faz POST no nosso webhook. parse_entrada() extrai as
    mensagens de texto (ignora recibos de entrega e outros eventos).
  • ENVIAR: enviar_texto() faz POST no Graph API pra mandar mensagem ao cliente.

Doc oficial: developers.facebook.com/docs/whatsapp/cloud-api
"""
import json
import urllib.request
from . import config


def enviar_texto(para: str, texto: str) -> dict:
    """Envia uma mensagem de texto pro número 'para' (formato 5591999990000)."""
    url = f"https://graph.facebook.com/{config.GRAPH_VERSION}/{config.WHATSAPP_PHONE_ID}/messages"
    corpo = json.dumps({
        "messaging_product": "whatsapp",
        "to": para,
        "type": "text",
        "text": {"body": texto},
    }).encode("utf-8")
    req = urllib.request.Request(url, data=corpo, method="POST")
    req.add_header("Authorization", f"Bearer {config.WHATSAPP_TOKEN}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"erro": e.code, "detalhe": e.read().decode("utf-8", "ignore")}
    except Exception as e:
        return {"erro": str(e)}


def parse_entrada(payload: dict) -> list:
    """Extrai mensagens de texto recebidas. Retorna lista de dicts:
       {"telefone": "...", "nome": "...", "texto": "..."}.
       Eventos sem mensagem (status de entrega etc.) viram lista vazia."""
    saida = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            contatos = {c.get("wa_id"): c.get("profile", {}).get("name", "")
                        for c in value.get("contacts", [])}
            for msg in value.get("messages", []):
                if msg.get("type") != "text":
                    continue  # ignora áudio/imagem/etc. por enquanto
                telefone = msg.get("from", "")
                saida.append({
                    "telefone": telefone,
                    "nome": contatos.get(telefone, ""),
                    "texto": msg.get("text", {}).get("body", ""),
                })
    return saida
