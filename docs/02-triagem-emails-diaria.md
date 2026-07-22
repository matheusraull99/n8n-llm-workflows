# 02 — Triagem Diária de Emails com LLM

Todo dia útil às 8h (America/Sao_Paulo), busca os emails não lidos das últimas 24h, pede ao Gemini um resumo com os TOP 5 prioritários e envia o "resumo do dia" por email.

## Nós

| Nó | Tipo | Função |
|----|------|--------|
| Todo Dia Util 8h | `scheduleTrigger` | Cron `0 8 * * 1-5` (timezone definido no workflow) |
| Gmail - Nao Lidos 24h | `gmail` | `getAll` com query `is:unread newer_than:1d`, limite 50, `alwaysOutputData` ligado |
| Consolidar Emails | `code` | Junta remetente/assunto/trecho (200 chars) de cada email em uma lista numerada e monta o prompt |
| Gemini - Resumir e Priorizar | `httpRequest` | POST `generateContent`, retry 3x |
| Extrair Resumo | `code` | Extrai o texto com fallback (mensagem padrão se o LLM falhar) |
| Gmail - Enviar Resumo do Dia | `gmail` | `send` texto puro para `$env.RESUMO_EMAIL_DESTINO` |

## Decisões de design

- **`alwaysOutputData` no Gmail**: sem emails não lidos, o fluxo continua e o LLM gera uma frase de "caixa limpa" em vez de o workflow morrer em silêncio.
- **Leitura defensiva do output do Gmail**: o formato "simplify" varia entre versões do node; o Code cobre `from.value[0].address`, `From` e `from` string.
- **Trecho truncado em 200 caracteres** por email: mantém o prompt pequeno (custo/latência) sem perder o contexto para priorização.
- Resposta pedida em **texto puro** (sem markdown) porque vai direto para o corpo de um email `emailType: text`.

## Teste

O gatilho é agendado; para testar, abra o workflow no n8n e use **Execute Workflow** (o Schedule Trigger é ignorado na execução manual e o fluxo roda a partir do Gmail).

Variáveis necessárias: `GEMINI_API_KEY`, `RESUMO_EMAIL_DESTINO` e credencial Gmail OAuth2 nos dois nodes do Gmail.
