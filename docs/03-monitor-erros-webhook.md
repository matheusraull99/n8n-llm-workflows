# 03 — Monitor de Erros via Webhook

Endpoint central de erros para outros sistemas/RPAs: recebe `{origem, erro, payload}`, enriquece com timestamp e severidade, alerta em tempo real quando é grave e mantém log completo em planilha.

## Nós

| Nó | Tipo | Função |
|----|------|--------|
| Webhook de Erro | `webhook` | `POST /webhook/monitor-erros`, responde imediatamente (`onReceived`) para não segurar o sistema que reportou |
| Enriquecer Evento | `code` | Adiciona `timestamp` ISO e calcula `severidade` (alta/normal) por palavras-chave (`fatal`, `timeout`, `exception`, `500`...) |
| Severidade Alta? | `if` | `severidade == "alta"` |
| Enviar Alerta | `httpRequest` | POST para `$env.ALERT_WEBHOOK_URL` com corpo `{"text": "..."}` (compatível com Slack incoming webhook e gateways genéricos), retry 3x |
| Registrar no Log de Erros | `googleSheets` | Append na aba `LogErros` — recebe os dois ramos do IF |

## Decisões de design

- **Resposta imediata do webhook** (`onReceived`): quem reporta o erro não espera o processamento — importante quando o chamador é um RPA no meio de uma execução.
- **Severidade por palavra-chave, não por LLM**: alerta de erro precisa ser rápido, barato e determinístico; LLM aqui seria custo e latência sem ganho.
- **Payload truncado em 1000 caracteres** antes de ir para a planilha, evitando estourar limite de célula.
- O alerta só dispara no ramo de severidade alta, mas **todo evento cai no log** (o ramo "alta" passa pelo alerta e converge para o mesmo append).

## Teste

```bash
curl -X POST "https://SEU_N8N/webhook/monitor-erros" \
  -H "Content-Type: application/json" \
  -d '{
    "origem": "rpa-emissao-guias",
    "erro": "TimeoutError: portal nao respondeu apos 3 tentativas",
    "payload": {"card_id": 12345, "etapa": "download_guia"}
  }'
```

Esse exemplo contém `timeout` → severidade `alta` → dispara o alerta e registra no log. Troque o texto do erro (ex.: `"campo opcional ausente"`) para ver o caminho de severidade `normal` (só log).
