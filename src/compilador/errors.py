class CompilerError(Exception):
    """Erro base do compilador."""


class LexicalError(CompilerError):
    """Erro quando o lexer encontra um caracter invalido."""


class ParseError(CompilerError):
    """Erro quando o parser encontra sintaxe invalida."""


class SemanticError(CompilerError):
    """Erro quando a analise semantica falha."""

