from pydantic import BaseModel

class TranscricaoResponse(BaseModel):
    nome_arquivo: str
    total_paginas: int
    texto: str