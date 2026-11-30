import base64
import io
import os
import re
import logging

import pypdfium2 as pdfium

from app.services.llm_service import LlmService

log = logging.getLogger(__name__)

OCR_ESCALA = float(os.environ.get("OCR_ESCALA", 2))
OCR_QUALIDADE_JPEG = int(os.environ.get("OCR_QUALIDADE_JPEG", "85"))
OCR_TENTATIVAS = int(os.environ.get("OCR_TENTATIVAS", "3"))
_RECUSA_RE = re.compile(r"^\s*(i'?m sorry|i am sorry|i can'?t|i cannot|sorry,|desculpe|não posso|nao posso|lamento)", re.I)
_CERCA_RE = re.compile(r"^\s*```[a-z]*\s*$", re.M)

def parece_recusa(texto: str) -> bool:
    """O modelo ás vezes se recusa a ler a página (aleatório, mesmo com temperatura 0)"""
    return len(texto) < 300 and bool(_RECUSA_RE.match(texto))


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

    def transcrever_pagina(self, pagina) -> str:
        imagem = self._imagem_base64(pagina)

        for tentativa in range(1, OCR_TENTATIVAS + 1):
            texto = _CERCA_RE.sub("", self._llm.transcrever_imagem(imagem)).strip()

            if not parece_recusa(texto):
                return texto

            log.warning("OCR recusado pelo modelo (tentativa %d/%d): %r", tentativa, OCR_TENTATIVAS, texto[:80])

        return "" # a pagina fica em paginas_sem_texto

    def transcrever_paginas(self, conteudo: bytes, paginas: list[int]) -> dict[int, str]:
        """páginas: índices começando com 0. Devolve {índice: texto}"""
        doc = pdfium.PdfDocument(conteudo)

        try:
            return {i: self.transcrever_pagina(doc[i]) for i in paginas}
        finally:
            doc.close()