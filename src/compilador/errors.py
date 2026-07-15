class CompilerError(Exception):
    """Base class for compiler errors."""


class LexicalError(CompilerError):
    """Raised when the lexer finds an invalid character."""


class ParseError(CompilerError):
    """Raised when the parser finds invalid syntax."""


class SemanticError(CompilerError):
    """Raised when semantic validation fails."""

