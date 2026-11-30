import os
from io import BytesIO
from pypdf import PdfReader
from app.schemas.transcricao import TranscricaoResponse
from app.exceptions import ArquivoMuitoGrandeError, PdfInvalidoError
from app.services.ocr_service import OcrService

TAMANHO_MAXIMO_BYTES = 10 * 1024 * 1024  # 10 MB
OCR_MIN_CARACTERES = int(os.environ.get("OCR_MIN_CARACTERES", "20"))
OCR_MAX_PAGINAS = int(os.environ.get("OCR_MAX_PAGINAS", "10"))


class PdfService:
    def __init__(self, ocr: OcrService | None = None):
        self._ocr = ocr


    def transcrever(self, conteudo: bytes, nome_arquivo: str) -> TranscricaoResponse:
        if len(conteudo) > TAMANHO_MAXIMO_BYTES:
            raise ArquivoMuitoGrandeError("O arquivo excede o limite de 10 MB")

        if not conteudo.startswith(b"%PDF"):
            raise PdfInvalidoError("O arquivo enviado não é um PDF válido")        

        try:
            leitor = PdfReader(BytesIO(conteudo))
            paginas_texto = [pagina.extract_text() or "" for pagina in leitor.pages]
        except Exception as e:
            raise PdfInvalidoError("PDF corrompido ou protegido por senha") from e

        # Se for uma página escaneada: a camada de texto vem vazia ou só com lixo
        sem_texto = [i for i, texto in enumerate(paginas_texto) if len(texto.strip()) < OCR_MIN_CARACTERES]
        paginas_ocr: list[int] = []

        if sem_texto and self._ocr:
            tentadas = sem_texto[:OCR_MAX_PAGINAS]
            lidas = self._ocr.transcrever_paginas(conteudo, tentadas)

            for i, texto in lidas.items():
                paginas_texto[i] = texto

            paginas_ocr = [i for i in tentadas if lidas.get(i)]
        
        return TranscricaoResponse(
            nome_arquivo=nome_arquivo,
            total_paginas=len(leitor.pages),
            texto="\n".join(paginas_texto).strip(),
            paginas_ocr=[i + 1 for i in paginas_ocr],
            paginas_sem_texto=[i + 1 for i in sem_texto if i not in paginas_ocr],
        )