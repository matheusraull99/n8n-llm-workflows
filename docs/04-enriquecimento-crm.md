# 04 — Enriquecimento de CRM via CNPJ + LLM

Recebe `{nome, cnpj}` de um novo cliente, consulta os dados públicos na BrasilAPI, gera uma nota de abordagem comercial de 2 frases com o Gemini e distribui o resultado para o CRM e para uma planilha de backup.

## Nós

| Nó | Tipo | Função |
|----|------|--------|
| Webhook Novo Cliente | `webhook` | `POST /webhook/enriquecer-cliente`, resposta imediata (`onReceived`) |
| Validar CNPJ | `code` | Remove máscara (`\D`), exige 14 dígitos, falha cedo com mensagem clara |
| BrasilAPI - Consultar CNPJ | `httpRequest` | GET `https://brasilapi.com.br/api/cnpj/v1/{{cnpj}}` (API pública, sem chave), retry 3x |
| Mesclar Dados | `code` | Combina entrada + razão social, CNAE, porte, município/UF, situação cadastral, telefone; monta o prompt |
| Gemini - Nota Comercial | `httpRequest` | POST `generateContent`, pede EXATAMENTE 2 frases, retry 3x |
| Extrair Nota | `code` | Fallback seguro se o LLM falhar; remove o campo `prompt` do item final |
| Atualizar CRM | `httpRequest` | POST do objeto completo para `$env.CRM_API_URL` (endpoint parametrizado — adapte ao seu CRM) |
| Backup na Planilha | `googleSheets` | Append na aba `Enriquecimento` |

## Decisões de design

- **Fan-out no final**: `Extrair Nota` alimenta CRM **e** planilha em paralelo (duas conexões saindo do mesmo output) — se o CRM estiver fora, o backup ainda acontece.
- **CRM parametrizado por variável** (`CRM_API_URL`): o workflow não fica acoplado a um CRM específico; basta apontar para o endpoint/webhook de entrada do seu (Pipedrive, HubSpot, Bitrix24 etc. — todos aceitam POST JSON).
- **BrasilAPI sem chave**: fonte pública de dados de CNPJ; o retry cobre a instabilidade ocasional.
- **O prompt nunca vaza**: o Code final desestrutura `{ prompt, ...dados }` e envia só os dados de negócio adiante.

## Teste

```bash
curl -X POST "https://SEU_N8N/webhook/enriquecer-cliente" \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "Carlos Pereira",
    "cnpj": "06.990.590/0001-23"
  }'
```

(O CNPJ do exemplo é o da Google Brasil, público. A máscara é aceita — o workflow normaliza para 14 dígitos.)

Variáveis necessárias: `GEMINI_API_KEY`, `CRM_API_URL` e credencial Google Sheets no node de backup.
