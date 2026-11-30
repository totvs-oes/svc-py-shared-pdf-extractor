from typing import Any
from pydantic import BaseModel, Field

# class ExtracaoRequest(BaseModel):
#     prompt: str = Field(..., description="Instrução para o LLM sobre o que extrair do PDF")
#     model: str = Field(None, description="Modelo LLM (padrão: gpt-4o)")
#     temperature: float = Field(0.1, ge=0.0, le=2.0)


class ExtracaoResponse(BaseModel):
    nome_arquivo: str
    total_paginas: int
    modelo_usado: str
    paginas_ocr: list[int]
    resultado: Any # JSON parseado retornado pelo LLM