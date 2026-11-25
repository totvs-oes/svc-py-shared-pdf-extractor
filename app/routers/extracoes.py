from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status, Form
from app.exceptions import ArquivoMuitoGrandeError, LlmError, LlmRespostaInvalidaError, PdfInvalidoError
from app.schemas.extracao import ExtracaoResponse
from app.services.llm_service import LlmService
from app.services.pdf_service import PdfService

router = APIRouter(prefix="/extracoes", tags=["Extrações"])

def _token_do_header(authorization: str | None = Header(default=None)) -> str | None:
    """Extrair o Bearer token do header Authorization, se presente """
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1]
    return None


@router.post("/", response_model=ExtracaoResponse, status_code=status.HTTP_200_OK)
async def extrair_pdf(
    arquivo: UploadFile = File(...),
    prompt: str = Form(...),
    model: str | None = Form(default=None),
    temperature: float = Form(default=0.0),
    schema: str | None = Form(default=None), #JSON Schema como string
    token : str | None = Depends(_token_do_header),
):
    if arquivo.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Apenas arquivos PDF são aceitos",
        )

    conteudo = await arquivo.read()

    try:
        transcricao = PdfService().transcrever(conteudo=conteudo, nome_arquivo=arquivo.filename or "document.pdf")
    except ArquivoMuitoGrandeError as e:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(e))
    except PdfInvalidoError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))


    try:
        llm = LlmService(api_key=token)
        resultado, modelo_usado = llm.extrair(
            texto_pdf=transcricao.texto,
            prompt=prompt,
            model=model,
            temperature=temperature,
            schema=schema,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    except LlmRespostaInvalidaError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))
    except LlmError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    return ExtracaoResponse(
        nome_arquivo=transcricao.nome_arquivo,
        total_paginas=transcricao.total_paginas,
        modelo_usado=modelo_usado,
        resultado=resultado,
    )