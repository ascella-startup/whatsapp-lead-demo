# 🏠 Aurora — Atendente de WhatsApp da Imobiliária (Projeto Real)

Primeiro projeto **de verdade**: pega o agente da Semana 1 (LangGraph + ferramentas +
memória + human-in-the-loop) e pluga ele no mundo — **webhook de WhatsApp**, **site
(painel do corretor)** e **banco de dados**.

```
   Cliente no WhatsApp
          │  (mensagem)
          ▼
   Meta Cloud API  ──POST──►  /webhook  (FastAPI)
                                  │
                                  ▼
                          Agente LangGraph  ──► busca imóvel / FAQ / CEP
                                  │
                    quer salvar lead? PAUSA (interrupt)
                                  │
                                  ▼
                          Banco (SQLite)  ◄──►  Painel do corretor (/)
                                  │                    │
                          lead "pendente"      corretor APROVA
                                  │                    │
                                  ▼                    ▼
                          Agente RETOMA  ──► resposta final vai pro cliente
```

O coração do produto: **nada que mexe no mundo (salvar lead) acontece sem o OK do
corretor.** É o Nível 1 da escada de autonomia da sua estratégia.

---

## 📁 Estrutura

```
projeto-imobiliaria/
├── app/
│   ├── config.py        # lê o .env (chaves, tokens, caminhos)
│   ├── db.py            # banco da aplicação: conversas, mensagens, leads
│   ├── ferramentas.py   # as 4 ferramentas (buscar_imoveis, faq, cep, salvar_lead)
│   ├── agente.py        # monta o agente LangGraph; processar() e retomar()
│   ├── whatsapp.py      # falar com a Meta Cloud API (receber/enviar)
│   ├── main.py          # FastAPI: webhook + API do painel + serve o site
│   └── static/painel.html   # o painel do corretor (1 arquivo, sem build)
├── dados/
│   ├── imoveis.db       # catálogo (10 imóveis) — reusado da trilha técnica
│   ├── faq_imobiliaria.txt
│   ├── app.db           # criado ao rodar (conversas/leads)
│   └── memoria.db       # criado ao rodar (memória do agente)
├── requirements.txt
├── .env.example         # modelo — copie para .env e preencha
└── README.md
```

---

## 🚀 Como rodar (local, no seu PC)

### 1. Instalar dependências

```bash
cd projeto-imobiliaria
python -m venv .venv
.venv\Scripts\activate        # Windows  (no Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

### 2. Configurar o .env

Copie `.env.example` para `.env` e preencha pelo menos a `ANTHROPIC_API_KEY`.
(Os campos do WhatsApp podem ficar vazios por enquanto — dá pra testar tudo no
**simulador** sem WhatsApp configurado.)

### 3. Subir o servidor

```bash
uvicorn app.main:app --reload --port 8000
```

Abra **http://localhost:8000** → é o painel do corretor.

### 4. Testar SEM WhatsApp (recomendado primeiro)

No painel, use a caixa **"🧪 Simulador de cliente"** (coluna direita). Mande:

1. `Quero um apê de 2 quartos até 450 mil`  → o agente busca no banco
2. `Como funciona o financiamento?`          → ele lê o FAQ
3. `Gostei! Sou o João, (91) 99999-0000`     → ele **pausa** e aparece um
   **lead pendente** pra você **Aprovar / Recusar**. Ao aprovar, a resposta final
   aparece na conversa.

Isso exercita o fluxo inteiro (agente + banco + human-in-the-loop) sem depender do Meta.

---

## 📲 Plugar no WhatsApp de verdade (Meta Cloud API)

> Só depois que o simulador estiver redondo. Resumo do caminho oficial e gratuito.

### A. Criar o app no Meta

1. Entre em **developers.facebook.com** → *My Apps* → *Create App* → tipo **Business**.
2. Adicione o produto **WhatsApp**. Ele já te dá um **número de teste** e um
   **token temporário** (24h).
3. Em *API Setup*, copie:
   - **Phone number ID** → vai no `.env` como `WHATSAPP_PHONE_ID`
   - **Temporary access token** → vai no `.env` como `WHATSAPP_TOKEN`
4. Ainda em *API Setup*, adicione o **seu** número de celular na lista de
   destinatários de teste (sem isso, o número de teste só fala com números verificados).

### B. Expor seu PC pra internet com ngrok

O Meta precisa de uma URL pública pra entregar as mensagens. Com o `uvicorn` rodando
na porta 8000, abra outro terminal:

```bash
ngrok http 8000
```

Copie a URL `https://....ngrok-free.app`.

### C. Configurar o webhook

1. No painel do Meta → WhatsApp → *Configuration* → **Webhook** → *Edit*.
2. **Callback URL:** `https://....ngrok-free.app/webhook`
3. **Verify token:** o mesmo valor que está no seu `.env` em `VERIFY_TOKEN`.
4. Clique *Verify and save* (o Meta chama seu `GET /webhook` e confere o token).
5. Em *Webhook fields*, assine **`messages`**.

### D. Testar

Mande uma mensagem do seu celular pro número de teste. Ela cai no `/webhook`,
o agente responde, e os leads aparecem no painel pra aprovação. ✅

> ⚠️ Token temporário expira em 24h. Pra produção, gere um **token permanente**
> (System User no Meta Business) — mas isso é só quando tiver cliente de verdade.

---

## 🧠 O que cada peça ensina

| Peça | Conceito |
|---|---|
| `whatsapp.py` | webhook: verificação (GET) + recebimento (POST) + envio via Graph API |
| `main.py` (BackgroundTasks) | responder 200 rápido e processar depois (o Meta reenvia se demorar) |
| `agente.py` (`interrupt`/`Command`) | human-in-the-loop **assíncrono**: a pausa atravessa requisições HTTP |
| `db.py` | separar a memória do agente (LLM) do banco "espelho" legível pro humano |
| `painel.html` | front simples que faz *polling* da API a cada 3s |

---

## 🔜 Próximos passos (quando fizer sentido)

- **Confiabilidade (Semana 2):** retries quando a API falha, guardrails, logs/tracing.
- **Mídia:** hoje só trata texto; aceitar áudio/imagem é um passo a mais.
- **Deploy 24/7:** sair do ngrok pra um servidor (Railway/Render) — só quando tiver cliente.
- **Postgres:** trocar SQLite por Postgres pra produção (você já anotou isso no PROGRESSO).

---

*Feito como evolução natural da Semana 1. O demo virou produto: mesma cabeça do agente,
agora com corpo (WhatsApp), casa (banco) e vitrine (painel).*

---

## 🚀 Deploy + Supabase (produção, quando tiver cliente)

> Só vale a pena quando alguém vai usar 24/7. Pra demonstrar/vender, local + simulador basta.

### Por que precisa de banco externo
No servidor de deploy o disco é **efêmero**: a cada atualização o SQLite é recriado do zero e os dados somem. Por isso a produção usa Postgres (Supabase) — um banco que vive fora do servidor.

### O código já está pronto pros dois
A escolha é automática pela variável `DATABASE_URL`:

- **vazia** → SQLite local (`dados/app.db` + `dados/memoria.db`) — seu PC.
- **preenchida** → Postgres/Supabase — produção.

Nada no resto do código muda; `db.py` e `agente.py` se viram sozinhos com a string certa. (O catálogo `imoveis.db` continua em SQLite read-only, embarcado no projeto — dado de leitura não precisa de banco externo.)

### Passo 1 — Supabase
1. Crie um projeto em **supabase.com** (free).
2. Vá em **Project Settings → Database → Connection string → URI**.
3. Copie a string `postgresql://postgres:SENHA@db.xxxx.supabase.co:5432/postgres`.
4. Teste **local** primeiro: cole essa string no `DATABASE_URL` do seu `.env` e rode o app. As tabelas são criadas sozinhas (`db.init()` + `setup()` do checkpointer). Mande algumas mensagens no simulador e veja as linhas aparecerem no **Table Editor** do Supabase.

### Passo 2 — Deploy (Railway ou Render)
1. Suba o projeto no **GitHub** (o `.gitignore` já protege `.env` e os bancos locais).
2. No **Railway** (ou Render): *New Project → Deploy from GitHub repo*.
3. O `Procfile` já diz como iniciar: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
4. Em **Variables/Environment**, cadastre as mesmas chaves do `.env`:
   `ANTHROPIC_API_KEY`, `DATABASE_URL` (a da Supabase), `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `VERIFY_TOKEN`.
5. Deploy. O host te dá uma **URL pública fixa** (ex.: `https://aurora.up.railway.app`) — é ela que substitui o ngrok.

### Passo 3 — Meta aponta pro servidor
No webhook do Meta, troque a URL do ngrok pela do servidor: `https://seu-app.up.railway.app/webhook` (mesmo `VERIFY_TOKEN`). Pronto: rodando 24/7, dados no Postgres, atendendo no WhatsApp.

### Ordem recomendada
Supabase (migra o banco, testa local) → Deploy (sobe com tudo funcionando) → Meta (troca a URL). Um passo de cada vez.
