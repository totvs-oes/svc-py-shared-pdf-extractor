import base64
import io
import os

import pypdfium2 as pdfium

from app.services.llm_service import LlmService

OCR_ESCALA = float(os.environ.get("OCR_ESCALA", 2))
OCR_QUALIDADE_JPEG = int(os.environ.get("OCR_QUALIDADE_JPEG", "85"))


class OcrService:
    """Transcreve páginas sem texto (PDF Escaneado) enviando a imagem da página para um LLM com visão"""
    def __init__(self, llm: LlmService):
        self._llm = llm

    @staticmethod
    def _imagem_base64(pagina) -> str:
        imagem = pagina.render(scale=OCR_ESCALA).to_pil().convert("RGB")
        buf = io.BytesIO()
        imagem.save(buf, format="JPEG", quality=OCR_QUALIDADE_JPEG)
        return base64.b64encode(buf.getvalue()).decode()

    def transcrever_paginas(self, conteudo: bytes, paginas: list[int]) -> dict[int, str]:
        """páginas: índices começando com 0. Devolve {índice: texto}"""
        doc = pdfium.PdfDocument(conteudo)

        try:
            return {i: self._llm.transcrever_imagem(self._imagem_base64(doc[i])) for i in paginas}
        finally:
            doc.close()