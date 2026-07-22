# n8n + LLM Workflows

Coleção de workflows **n8n** prontos para importar, combinando automação de processos com **LLM (Google Gemini)** para classificação, resumo e enriquecimento de dados — integrados a webhooks, Google Sheets, Gmail e APIs públicas brasileiras.

Cada workflow é um JSON no formato de export do n8n (versão 1.x), escrito com nodes core (`webhook`, `httpRequest`, `code`, `if`, `set`, `googleSheets`, `gmail`, `scheduleTrigger`, `respondToWebhook`) para máxima compatibilidade entre versões.

## Workflows

| # | Workflow | Gatilho | O que faz | Integrações |
|---|----------|---------|-----------|-------------|
| 01 | [Lead Intake + Classificação](workflows/01-lead-intake-classificacao.json) | Webhook (POST) | Recebe lead, valida/normaliza, classifica com LLM (intenção, urgência 1-5, resumo de 1 linha), registra em planilha e responde ao chamador com o resultado | Gemini, Google Sheets |
| 02 | [Triagem Diária de Emails](workflows/02-triagem-emails-diaria.json) | Schedule (dia útil, 8h) | Busca emails não lidos das últimas 24h, consolida, pede ao LLM um resumo com os TOP 5 prioritários e envia o "resumo do dia" por email | Gmail, Gemini |
| 03 | [Monitor de Erros](workflows/03-monitor-erros-webhook.json) | Webhook (POST) | Recebe eventos de erro de outros sistemas/RPAs, enriquece (timestamp, severidade por palavras-chave), alerta via webhook quando a severidade é alta e registra tudo em log | Webhook de alerta (Slack/WhatsApp genérico), Google Sheets |
| 04 | [Enriquecimento de CRM](workflows/04-enriquecimento-crm.json) | Webhook (POST) | Recebe nome + CNPJ, consulta a BrasilAPI, mescla os dados públicos, gera nota de abordagem comercial de 2 frases com LLM e envia para o CRM + backup em planilha | BrasilAPI, Gemini, CRM (HTTP genérico), Google Sheets |

## Fluxo do workflow 01 (visão geral)

```mermaid
flowchart LR
    A[Webhook Lead\nPOST /lead-intake] --> B[Code\nValidar e Normalizar]
    B --> C[HTTP Request\nGemini - Classificar]
    C --> D[Code\nParse Defensivo]
    D --> E{IF\nUrgencia >= 4?}
    E -- sim --> F[Set\nurgente = SIM]
    E -- nao --> G[Set\nurgente = NAO]
    F --> H[Google Sheets\nAppend Lead]
    G --> H
    H --> I[Respond to Webhook\nJSON com a classificacao]
```

## Como importar no n8n

1. Abra o n8n (self-hosted ou cloud).
2. Menu **Workflows → Import from File** (ou `Ctrl+O` no editor) e selecione o JSON desejado da pasta `workflows/`.
3. Repita para cada workflow.
4. Configure as credenciais e variáveis (abaixo) e ative o workflow.

Alternativa via CLI (self-hosted):

```bash
n8n import:workflow --input=workflows/01-lead-intake-classificacao.json
```

## Configuração de credenciais e variáveis

As credenciais **nunca** ficam dentro dos JSONs — os workflows referenciam variáveis de ambiente e credenciais nativas do n8n.

### Gemini (variável de ambiente)

Os nodes HTTP que chamam o Gemini usam `{{ $env.GEMINI_API_KEY }}` no header `x-goog-api-key`. Defina a variável no ambiente do n8n:

```bash
# self-hosted (docker-compose / .env)
GEMINI_API_KEY=sua_chave_do_ai_studio
```

Chave gratuita em: https://aistudio.google.com/apikey

> Para que `$env` funcione, o n8n self-hosted pode exigir `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`. Alternativa: troque a expressão por uma credencial "Header Auth" nativa do n8n.

### Google Sheets e Gmail (OAuth nativo do n8n)

1. Em **Credentials → Add credential**, crie `Google Sheets OAuth2 API` e `Gmail OAuth2` seguindo o assistente do n8n (requer um projeto no Google Cloud com as APIs habilitadas).
2. Abra cada node do Google Sheets/Gmail nos workflows importados e selecione a credencial criada.
3. Nos nodes de Google Sheets, substitua `SEU_SPREADSHEET_ID_AQUI` pelo ID da sua planilha (o trecho da URL entre `/d/` e `/edit`). As abas esperadas: `Leads`, `LogErros`, `Enriquecimento`.

### Demais variáveis de ambiente

| Variável | Usada em | Descrição |
|----------|----------|-----------|
| `GEMINI_API_KEY` | 01, 02, 04 | Chave da API do Gemini |
| `RESUMO_EMAIL_DESTINO` | 02 | Email que recebe o resumo diário |
| `ALERT_WEBHOOK_URL` | 03 | Webhook de alerta (Slack incoming webhook, gateway de WhatsApp etc.) |
| `CRM_API_URL` | 04 | Endpoint do seu CRM que recebe o cliente enriquecido |

## Boas práticas aplicadas

- **Parse defensivo da resposta do LLM**: todo output do Gemini passa por um node Code que remove cercas de markdown, faz `JSON.parse` dentro de `try/catch`, valida enums (`comercial|suporte|spam`), faz clamp de faixas numéricas (urgência 1-5) e aplica valores padrão seguros — o workflow nunca quebra por causa de uma resposta fora do formato.
- **Retry nas chamadas HTTP**: todos os nodes `httpRequest` (Gemini, BrasilAPI, alerta, CRM) têm `retryOnFail: true` com 3 tentativas e 2s de espera, além de timeout explícito — resiliência contra instabilidade de APIs externas.
- **Separação credencial × workflow**: nenhum segredo dentro do JSON; chaves via `$env` e OAuth via credenciais nativas do n8n. Os JSONs podem ser versionados e compartilhados sem risco.
- **Validação na entrada**: webhooks validam e normalizam o payload (email com regex, CNPJ com 14 dígitos) e falham cedo com mensagem clara, antes de gastar chamada de LLM.
- **Prompts que pedem JSON estrito** com formato explícito e `temperature: 0.2`, reduzindo variação da resposta.
- **Leitura defensiva de outputs de nodes** (ex.: formato do Gmail varia entre versões — o Code node cobre múltiplos formatos de remetente/assunto).
- **Validador automatizado** (`validar.py`): garante que todo JSON do repositório parseia, tem os campos obrigatórios do formato de export do n8n, IDs únicos, conexões consistentes e posições válidas.

## Validação

```bash
python validar.py
```

Saída esperada:

```
[OK]     01-lead-intake-classificacao.json  (9 nodes, 8 conexoes)
[OK]     02-triagem-emails-diaria.json  (6 nodes, 5 conexoes)
[OK]     03-monitor-erros-webhook.json  (5 nodes, 4 conexoes)
[OK]     04-enriquecimento-crm.json  (8 nodes, 6 conexoes)

Resultado: 4/4 workflows validos.
```

## Documentação por workflow

Detalhes de cada fluxo (nós, decisões de design e payloads de teste com `curl`) em [`docs/`](docs/):

- [01 — Lead Intake + Classificação](docs/01-lead-intake-classificacao.md)
- [02 — Triagem Diária de Emails](docs/02-triagem-emails-diaria.md)
- [03 — Monitor de Erros](docs/03-monitor-erros-webhook.md)
- [04 — Enriquecimento de CRM](docs/04-enriquecimento-crm.md)

## Estrutura do repositório

```
n8n-llm-workflows/
├── README.md
├── validar.py           # valida o formato de export dos JSONs
├── workflows/           # 4 workflows prontos para importar
└── docs/                # 1 doc curto por workflow
```

---

Feito por **Matheus Raul** — automação de processos (RPA) e integrações com LLM.
