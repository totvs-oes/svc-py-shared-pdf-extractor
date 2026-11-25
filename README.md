# API de Leitura e Extração de PDFs

API genérica para leitura de arquivos PDF e extração estruturada de informações via LLM. Construída com FastAPI, compatível com qualquer provedor que siga a interface OpenAI (OpenAI, Azure OpenAI, proxies corporativos etc.).

## O que ela faz

Dois endpoints independentes:

| Endpoint | O que faz |
|---|---|
| `POST /api/v1/transcricoes` | Extrai o texto bruto do PDF (determinístico, sem LLM) |
| `POST /api/v1/extracoes` | Extrai texto + envia ao LLM com um prompt, retorna JSON estruturado |

A separação é intencional: quem só precisa do texto usa `/transcricoes`; quem precisa de campos estruturados usa `/extracoes` e define o que extrair via prompt.

## Estrutura do projeto

```
app/
├── main.py                  # entrypoint FastAPI, registro de routers e handlers de erro
├── exceptions.py            # exceções de domínio
├── routers/
│   ├── transcricoes.py      # endpoint de extração de texto puro
│   └── extracoes.py         # endpoint de extração estruturada via LLM
├── services/
│   ├── pdf_service.py       # lógica de leitura do PDF (pypdf)
│   └── llm_service.py       # lógica de chamada ao LLM
└── schemas/
    ├── transcricao.py       # modelos de request/response do /transcricoes
    └── extracao.py          # modelos de request/response do /extracoes
```

## Instalação

**Pré-requisito:** Python 3.11+

```bash
git clone <url-do-repo>
cd svc-py-shared-pdf-extractor

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

pip install -r requirements.txt
```

## Configuração

Crie um arquivo `.env` na raiz (nunca comite esse arquivo):

```env
# URL base do provedor LLM (qualquer um compatível com OpenAI)
LLM_BASE_API_URL=https://proxy.exemplo.com

# Modelo padrão usado quando o cliente não especifica
LLM_MODEL=gpt-4o

# Temperature padrão (0 = mais determinístico, 2 = mais criativo)
LLM_DEFAULT_TEMPERATURE=0.1

# Token padrão para uso local/dev (opcional — pode ser passado por header)
TOKEN_API_LLM=
```

Veja `.env.example` para o template completo.

## Executando

```bash
uvicorn app.main:app --reload
```

A documentação interativa fica disponível em `http://localhost:8000/docs`.

---

## Endpoints

### `POST /api/v1/transcricoes`

Extrai o texto de um PDF. Não usa LLM, não precisa de token.

**Form data:**
| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `arquivo` | file | ✅ | Arquivo PDF (máx. 10 MB) |

**Exemplo:**

```bash
curl -X POST http://localhost:8000/api/v1/transcricoes \
  -F 'arquivo=@orcamento.pdf'
```

**Resposta:**

```json
{
  "nome_arquivo": "orcamento.pdf",
  "total_paginas": 2,
  "texto": "ORÇAMENTO - 062304\nEmissão: 27/04/2026\n..."
}
```

---

### `POST /api/v1/extracoes`

Extrai texto do PDF e envia ao LLM com um prompt. Retorna JSON estruturado.

**Headers:**
| Header | Descrição |
|---|---|
| `Authorization: Bearer <token>` | Token do provedor LLM. Tem precedência sobre o `TOKEN_API_LLM` do `.env` |

**Form data:**
| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `arquivo` | file | ✅ | Arquivo PDF (máx. 10 MB) |
| `prompt` | string | ✅ | Instrução para o LLM sobre o que extrair |
| `model` | string | ❌ | Sobrescreve o `LLM_MODEL` do `.env` |
| `temperature` | float | ❌ | Sobrescreve o `LLM_DEFAULT_TEMPERATURE` do `.env` |
| `schema` | string (JSON) | ❌ | JSON Schema que o LLM deve seguir na resposta |

**Exemplo simples** (sem schema):

```bash
curl -X POST http://localhost:8000/api/v1/extracoes \
  -H 'Authorization: Bearer SEU_TOKEN' \
  -F 'arquivo=@orcamento.pdf' \
  -F 'prompt=Extraia em JSON: itens com descrição e preço unitário, prazo de entrega em dias, condição de pagamento. Use null quando não encontrar.'
```

**Resposta:**

```json
{
  "nome_arquivo": "orcamento.pdf",
  "total_paginas": 2,
  "modelo_usado": "gpt-4o",
  "resultado": {
    "itens": [
      { "descricao": "Bloco 9x19x39", "preco_unitario": 2694.81 },
      { "descricao": "Bloco 9x19x19", "preco_unitario": 1527.41 }
    ],
    "prazo_entrega_dias": null,
    "condicao_pagamento": "28 dias"
  }
}
```

**Exemplo com schema** (garante estrutura consistente na resposta):

```bash
curl -X POST http://localhost:8000/api/v1/extracoes \
  -H 'Authorization: Bearer SEU_TOKEN' \
  -F 'arquivo=@orcamento.pdf' \
  -F 'prompt=Extraia os dados do orçamento do fornecedor' \
  -F 'schema={
    "type": "object",
    "properties": {
      "itens": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "descricao":      { "type": "string" },
            "quantidade":     { "type": "number" },
            "preco_unitario": { "type": "number" },
            "unidade":        { "type": "string" }
          },
          "required": ["descricao", "preco_unitario"]
        }
      },
      "prazo_entrega_dias":  { "type": ["number", "null"] },
      "validade_dias":       { "type": ["number", "null"] },
      "condicao_pagamento":  { "type": ["string", "null"] },
      "frete":               { "type": ["string", "null"] }
    },
    "required": ["itens"]
  }'
```

Quando `schema` é informado, o LLM recebe o schema no prompt de sistema e é instruído a segui-lo.

---

## Token do LLM: duas formas de configurar

A API aceita o token de duas formas, com precedência clara:

```
1. Header Authorization: Bearer <token>   ← tem precedência
2. TOKEN_API_LLM no .env                  ← fallback para uso local
```

Isso permite que a API seja compartilhada entre times, onde cada time usa seu próprio token, sem precisar reconfigurar o servidor.

## Erros comuns

| Código | Causa |
|---|---|
| `413` | PDF maior que 10 MB |
| `415` | Arquivo enviado não é PDF |
| `422` | PDF corrompido ou protegido por senha |
| `401` | Token do LLM não informado (nem no header nem no `.env`) |
| `502` | Erro na chamada ao provedor LLM, ou LLM não retornou JSON válido |

## Limitações conhecidas

- PDFs escaneados (imagens sem texto) retornam texto vazio em `/transcricoes`. O `/extracoes` receberá texto vazio e o LLM pode não conseguir extrair nada útil. Suporte a OCR não está implementado.
- O campo `resultado` em `/extracoes` não é validado contra o `schema` informado — a conformidade depende do LLM. Para validação estrita, implemente com a biblioteca `jsonschema`.
- Limite de 10 MB por arquivo.
