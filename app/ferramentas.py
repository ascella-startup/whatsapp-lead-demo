"""
ferramentas.py - as 4 ferramentas do atendente (herdadas do Dia 5/7).

  1) buscar_imoveis  -> consulta o banco imoveis.db (SQL parametrizado)
  2) ler_faq         -> le o arquivo de perguntas frequentes
  3) consultar_cep   -> API publica ViaCEP
  4) salvar_lead     -> PAUSA pra aprovacao do corretor (human-in-the-loop)

O salvar_lead usa interrupt(): a aprovacao acontece no PAINEL (assincrona),
nao no input() do terminal. A ferramenta nao escreve no banco - quem registra
o lead e o backend, depois do OK. Aqui ela so GATILHA a pausa e devolve o texto.
"""
import json
import sqlite3
import urllib.request
from langchain_core.tools import tool
from langgraph.types import interrupt
from . import config


SYSTEM = """Voce e o atendente virtual da Imobiliaria Aurora (Belem/PA), atendendo pelo WhatsApp.
Seja simpatico, objetivo e prestativo. Como e WhatsApp, escreva mensagens CURTAS e diretas.
Seu trabalho:
- entender o que o cliente procura e buscar imoveis com a ferramenta buscar_imoveis;
- tirar duvidas sobre a imobiliaria com ler_faq;
- confirmar a regiao do cliente com consultar_cep quando ele der um CEP;
- SEMPRE que o cliente demonstrar interesse real OU pedir explicitamente pra ser
  marcado/registrado como interessado, pedir nome e telefone (se ainda nao tiver)
  e registrar com salvar_lead (nao deixe o lead escapar - e a regra de ouro).
  Esse registro vai pra APROVACAO de um corretor; deixe claro pro cliente que
  voce vai confirmar com a equipe e avisar depois. Nao prometa que ja esta fechado.
Nunca invente imoveis ou informacoes: use as ferramentas."""


@tool
def buscar_imoveis(bairro: str = "", tipo: str = "",
                   quartos_min: int = 0, preco_max: int = 0) -> str:
    """Busca imoveis DISPONIVEIS no banco da imobiliaria. Todos os filtros sao
    opcionais: bairro (ex.: 'Umarizal'), tipo ('apartamento' ou 'casa'),
    quartos_min (minimo de quartos), preco_max (preco maximo em reais)."""
    sql = "SELECT tipo,bairro,quartos,vagas,preco,descricao FROM imoveis WHERE status='disponivel'"
    params = []
    if bairro:
        sql += " AND bairro LIKE ?"; params.append("%" + bairro + "%")
    if tipo:
        sql += " AND tipo = ?"; params.append(tipo.lower())
    if quartos_min:
        sql += " AND quartos >= ?"; params.append(quartos_min)
    if preco_max:
        sql += " AND preco <= ?"; params.append(preco_max)
    sql += " ORDER BY preco"

    con = sqlite3.connect(config.DB_IMOVEIS)
    linhas = con.execute(sql, params).fetchall()
    con.close()

    if not linhas:
        return "Nenhum imovel disponivel com esses criterios."
    out = []
    for tipo_, bairro_, q, vagas, preco, desc in linhas:
        preco_fmt = ("%0.f" % preco)
        preco_fmt = "{:,.0f}".format(preco).replace(",", ".")
        out.append("- %s em %s, %s quarto(s), %s vaga(s), R$ %s - %s"
                   % (tipo_.capitalize(), bairro_, q, vagas, preco_fmt, desc))
    return ("%d imovel(is) encontrado(s):\n" % len(linhas)) + "\n".join(out)


@tool
def ler_faq() -> str:
    """Le o documento de perguntas frequentes da imobiliaria (horario, visitas,
    financiamento, documentacao, entrada, aluguel, taxas). Use para duvidas
    gerais sobre como a imobiliaria trabalha."""
    return config.FAQ.read_text(encoding="utf-8")


@tool
def consultar_cep(cep: str) -> str:
    """Consulta o endereco (bairro, cidade, estado) a partir de um CEP brasileiro
    usando a API publica ViaCEP. Use para confirmar a regiao do cliente."""
    cep_limpo = "".join(ch for ch in cep if ch.isdigit())
    if len(cep_limpo) != 8:
        return "CEP invalido (precisa de 8 digitos)."
    url = "https://viacep.com.br/ws/%s/json/" % cep_limpo
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            d = json.load(r)
    except Exception:
        return "Nao consegui consultar o CEP agora."
    if d.get("erro"):
        return "CEP %s nao encontrado." % cep_limpo
    return ("%s, %s - %s/%s" % (d.get("logradouro", ""), d.get("bairro", ""),
            d.get("localidade", ""), d.get("uf", ""))).strip(", ")


@tool
def salvar_lead(nome: str, telefone: str, interesse: str) -> str:
    """Salva um lead (cliente interessado). Use quando tiver nome, telefone e
    interesse do cliente. A gravacao exige aprovacao do corretor."""
    decisao = interrupt({
        "acao": "salvar_lead",
        "nome": nome,
        "telefone": telefone,
        "interesse": interesse,
    })
    aprovado = str(decisao).strip().lower() in ("s", "sim", "y", "yes", "ok", "aprovar")
    if aprovado:
        return ("Boa noticia, %s! Seu interesse foi APROVADO pela equipe. "
                "Um corretor ja vai te chamar pra dar sequencia. Obrigado!" % nome)
    return "Tudo bem! Por enquanto nao vou te registrar - se quiser, seguimos vendo opcoes por aqui."


TODAS = [buscar_imoveis, ler_faq, consultar_cep, salvar_lead]
