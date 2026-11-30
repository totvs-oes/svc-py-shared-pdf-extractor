from pydantic import BaseModel, Field



class TranscricaoResponse(BaseModel):
    nome_arquivo: str
    total_paginas: int
    texto: str
    paginas_ocr: list[int] = Field(default_factory=list, description="Páginas lidas por OCR (1 = primeira)")
    paginas_sem_texto: list[int] = Field(default_factory=list, description="Páginas sem texto que ficaram sem OCR")