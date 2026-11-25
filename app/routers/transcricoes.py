from fastapi import APIRouter, File, HTTPException, UploadFile, status, Depends
from app.schemas.transcricao import TranscricaoResponse
from app.services.pdf_service import PdfService

router = APIRouter(
    prefix="/transcricoes",
    tags=["Transcrições"],
)

def get_pdf_service() -> PdfService:
    return PdfService()

@router.post(
    "/",
    response_model=TranscricaoResponse,
    status_code=status.HTTP_200_OK,
)
async def transcrever_pdf(
    arquivo: UploadFile = File(...),
    service: PdfService = Depends(get_pdf_service)
    ):
        if arquivo.content_type != "application/pdf":
              raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail="Apenas arquivos PDF são aceitos",
                    )

        conteudo = await arquivo.read()
        nome = arquivo.filename or "documento.pdf"
        return service.transcrever(conteudo=conteudo, nome_arquivo=nome)

        