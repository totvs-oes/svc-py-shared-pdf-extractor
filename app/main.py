from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from app.exceptions import ArquivoMuitoGrandeError, PdfInvalidoError, LlmError, LlmRespostaInvalidaError
from app.routers import transcricoes, extracoes

app = FastAPI(
    title="API de transcrição de PDF",
    version="0.1.0"
)

@app.get("/")
def health_check():
    return {"status": "ok"}

@app.exception_handler(ArquivoMuitoGrandeError)
async def handle_arquivo_grande(_: Request, exc: ArquivoMuitoGrandeError):
    return JSONResponse(
        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        content={"detail": str(exc)},
    )

@app.exception_handler(PdfInvalidoError)
async def handle_pdf_invalido(_: Request, exc: PdfInvalidoError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": str(exc)},
    )

@app.exception_handler(LlmRespostaInvalidaError)
async def handle_pdf_invalido(_: Request, exc: LlmRespostaInvalidaError):
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"detail": str(exc)},
    )

@app.exception_handler(LlmError)
async def handle_llm_error(_: Request, exc: LlmError):
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"detail": str(exc)},
    )

app.include_router(transcricoes.router, prefix="/api/v1")
app.include_router(extracoes.router, prefix="/api/v1")