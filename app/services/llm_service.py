import json
import os
from openai import OpenAI, OpenAIError
from dotenv import load_dotenv
from app.exceptions import LlmError, LlmRespostaInvalidaError

load_dotenv()

def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Variável de ambiente '{name}' não configurada no .env")
    return value


class LlmService:
    def __init__(self, api_key: str | None = None):
        self._base_url = _require_env("LLM_BASE_API_URL")
        self._default_model = _require_env("LLM_MODEL")
        self._default_temperature = float(os.environ.get("LLM_DEFAULT_TEMPERATURE", "0.1"))

        key = api_key or os.environ.get("TOKEN_API_LLM")
        if not key:
            raise ValueError(
                "Token do LLM não informado. Passe no header Authorization."
            )

        self._client = OpenAI(base_url=self._base_url, api_key=key)

    def extrair(self, texto_pdf: str, prompt: str, model: str | None = None, temperature: float | None = None, schema: str | None = None):
        modelo = model or self._default_model
        temp = temperature if temperature is not None else self._default_temperature

        if schema:
            system_content = (
                "Você é um assistente que extrai informações de documentos. "
                "Responda SEMPRE com JSON válido seguindo EXATAMENTE este JSON Schema e nada mais — "
                "sem markdown, sem ```json, apenas o objeto JSON puro.\n\n"
                f"JSON Schema:\n{schema}"
            )
        else:
            system_content = (
                "Você é um assistente que extrai informações de documentos. "
                "Responda SEMPRE com JSON válido e nada mais — sem markdown, sem ```json, apenas o objeto JSON puro."
            )

        messages = [
            {
                "role": "system",
                "content": system_content,
            },
            {
                "role": "user",
                "content": f"TEXTO DO DOCUMENTO:\n\n{texto_pdf}\n\n---\n\n{prompt}"
            },
        ]

        try:
            response = self._client.chat.completions.create(
                model=modelo,
                messages=messages,
                temperature=temp,
                response_format={"type": "json_object"},
            )
        except OpenAIError as e:
            raise LlmError(f"Erro na chamada do proxy LLM: {e}") from e

        raw = response.choices[0].message.content or ""
        try:
            return json.loads(raw), modelo
        except json.JSONDecodeError as e:
            raise LlmRespostaInvalidaError(f"LLM não retornou JSON válido: {raw[:200]}") from e

    def transcrever_imagem(self, imagem_base64: str, model: str | None = None) -> str:
        """OCR: devolve o texto de uma página (imagem JPEG em base64)"""
        modelo = model or os.environ.get("LLM_MODEL_VISAO") or self._default_model

        try:
            response = self._client.chat.completions.create(
                model=modelo,
                temperature=0,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Você faz OCR de documentos. Transcreva fielmente todo o texto da imagem, linha a linha, "
                            "mantendo números, valores, datas e a ordem das colunas das tabelas. "
                            "Não resuma, não traduza e não comente. Se um trecho estiver ilegível, escreva [ilegível]"
                            "não use blocos de código markdown."
                        ),
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Transcreva esta página."},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{imagem_base64}"}},
                        ],
                    },
                ],
            )
        except OpenAIError as e:
            raise LlmError(f"Erro no OCR pelo proxy LLM: {e}") from e

        return (response.choices[0].message.content or "").strip()