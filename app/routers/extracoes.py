from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status, Form
from app.exceptions import ArquivoMuitoGrandeError, LlmError, LlmRespostaInvalidaError, PdfInvalidoError
from app.schemas.extracao import ExtracaoResponse
from app.services.llm_service import LlmService
from app.services.pdf_service import PdfService
from app.dependencies import ocr_ou_nada, token_do_header

router = APIRouter(prefix="/extracoes", tags=["Extrações"])


@router.post("/", response_model=ExtracaoResponse, status_code=status.HTTP_200_OK)
async def extrair_pdf(
    arquivo: UploadFile = File(...),
    prompt: str = Form(...),
    model: str | None = Form(default=None),
    temperature: float = Form(default=0.0),
    schema: str | None = Form(default=None), #JSON Schema como string
    token : str | None = Depends(token_do_header),
):
    if arquivo.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Apenas arquivos PDF são aceitos",
        )

    conteudo = await arquivo.read()

    try:
        transcricao = PdfService(ocr=ocr_ou_nada(token)).transcrever(
            conteudo=conteudo, nome_arquivo=arquivo.filename or "document.pdf"
        )
    except ArquivoMuitoGrandeError as e:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(e))
    except PdfInvalidoError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
    except LlmError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    if not transcricao.texto:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="O PDF não tem texto e o OCR não rodou (falta o token do LLM?)"
        )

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
        paginas_ocr=transcricao.paginas_ocr,
        resultado=resultado,
    )