from fastapi import Header
from app.services.llm_service import LlmService
from app.services.ocr_service import OcrService

def token_do_header(authorization: str | None = Header(default=None)) -> str | None:
    """Extrai o Bearer token do header Authorization, se presente"""
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1]
    return None


def ocr_ou_nada(token: str | None) -> OcrService | None:
    try:
        return OcrService(LlmService(api_key=token))
    except ValueError:
        return None