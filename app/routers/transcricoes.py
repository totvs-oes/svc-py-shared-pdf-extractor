from fastapi import APIRouter, File, HTTPException, UploadFile, status, Depends, Form
from app.schemas.transcricao import TranscricaoResponse
from app.services.pdf_service import PdfService
from app.dependencies import ocr_ou_nada, token_do_header
from app.exceptions import ArquivoMuitoGrandeError, LlmError, PdfInvalidoError

router = APIRouter(
    prefix="/transcricoes",
    tags=["Transcrições"],
)

@router.post(
    "/",
    response_model=TranscricaoResponse,
    status_code=status.HTTP_200_OK,
)
async def transcrever_pdf(
    arquivo: UploadFile = File(...),
    ocr: bool = Form(default=True),
    token: str | None = Depends(token_do_header),
    ):
        if arquivo.content_type != "application/pdf":
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Apenas arquivos PDF são aceitos",
                )

        conteudo = await arquivo.read()
        servico = PdfService(ocr=ocr_ou_nada(token) if ocr else None)

        try:
            return servico.transcrever(conteudo=conteudo, nome_arquivo=arquivo.filename or "documento.pdf")
        except ArquivoMuitoGrandeError as e:
            raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(e))
        except PdfInvalidoError as e:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
        except LlmError as e:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))
             

        