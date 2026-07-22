# 01 — Lead Intake + Classificação com LLM

Recebe leads via webhook, classifica com o Gemini (intenção, urgência, resumo), registra tudo em planilha e devolve a classificação na resposta HTTP.

## Nós

| Nó | Tipo | Função |
|----|------|--------|
| Webhook Lead | `webhook` | `POST /webhook/lead-intake`, responde via node dedicado (`responseNode`) |
| Validar e Normalizar | `code` | Valida nome/email/mensagem (regex de email), normaliza e monta o prompt |
| Gemini - Classificar Lead | `httpRequest` | POST `generateContent` (gemini-2.5-flash), retry 3x |
| Parse Defensivo | `code` | Remove markdown, `JSON.parse` com try/catch, valida enum de intenção, clamp de urgência 1-5, defaults seguros |
| Urgente? | `if` | `urgencia >= 4` |
| Sinalizar Urgente / Sinalizar Normal | `set` | Marca a coluna `urgente` como SIM/NAO |
| Registrar Lead na Planilha | `googleSheets` | Append na aba `Leads` |
| Responder Webhook | `respondToWebhook` | Devolve JSON com intenção, urgência e resumo |

## Decisões de design

- **Falha cedo**: lead sem campo obrigatório lança erro antes de qualquer chamada de LLM (economia de quota e log limpo).
- **`parse_ok` na planilha**: quando o LLM responde fora do formato, o lead entra com classificação padrão (`suporte`, urgência 3) e `parse_ok = false` para revisão humana.
- **Ambos os ramos do IF convergem** para o mesmo append — todo lead é registrado, urgente ou não.
- A resposta do webhook busca a classificação direto do node `Parse Defensivo` (via `$('Parse Defensivo')`), independente do output do Google Sheets.

## Teste

```bash
curl -X POST "https://SEU_N8N/webhook/lead-intake" \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "Ana Souza",
    "email": "ana.souza@empresa.com.br",
    "mensagem": "Preciso URGENTE de uma proposta para automatizar a emissao de notas fiscais, temos 300 por dia."
  }'
```

Resposta esperada (exemplo):

```json
{"status": "ok", "intencao": "comercial", "urgencia": 5, "resumo": "Lead pede proposta urgente para automatizar 300 NFs/dia."}
```
