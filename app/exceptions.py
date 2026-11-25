class ErroTranscricao(Exception):
    """ Erro base do domínio de transcrição"""

class ArquivoMuitoGrandeError(ErroTranscricao):
    pass

class PdfInvalidoError(ErroTranscricao):
    pass

class LlmError(Exception):
    """Erro na chamada ao LLM/proxy"""

class LlmRespostaInvalidaError(LlmError):
    """LLM respondeu, mas não retornou JSON válido"""
    pass