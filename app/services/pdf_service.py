from io import BytesIO
from pypdf import PdfReader
from app.schemas.transcricao import TranscricaoResponse
from app.exceptions import ArquivoMuitoGrandeError, PdfInvalidoError

TAMANHO_MAXIMO_BYTES = 10 * 1024 * 1024  # 10 MB


class PdfService:
    def transcrever(self, conteudo: bytes, nome_arquivo: str) -> TranscricaoResponse:
        if len(conteudo) > TAMANHO_MAXIMO_BYTES:
            raise ArquivoMuitoGrandeError("O arquivo excede o limite de 10 MB")

        if not conteudo.startswith(b"%PDF"):
            raise PdfInvalidoError("O arquivo enviado não é um PDF válido")        

        try:
            leitor = PdfReader(BytesIO(conteudo))
            paginas_texto = [pagina.extract_text() or "" for pagina in leitor.pages]
            texto_completo = "\n".join(paginas_texto).strip()
        except Exception as e:
            raise PdfInvalidoError("PDF corrompido ou protegido por senha") from e

        return TranscricaoResponse(
            nome_arquivo=nome_arquivo,
            total_paginas=len(leitor.pages),
            texto=texto_completo,
        )