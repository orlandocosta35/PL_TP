from __future__ import annotations

import ply.lex as lex

from .errors import LexicalError


# Palavras reservadas, que sao reconhecidas como tokens "especiais"
reserved = {
    "program": "PROGRAM",
    "var": "VAR",
    "begin": "BEGIN",
    "end": "END",
    "integer": "INTEGER_TYPE",
    "boolean": "BOOLEAN_TYPE",
    "array": "ARRAY",
    "of": "OF",
    "if": "IF",
    "then": "THEN",
    "else": "ELSE",
    "while": "WHILE",
    "do": "DO",
    "for": "FOR",
    "to": "TO",
    "div": "DIV",
    "mod": "MOD",
    "and": "AND",
    "or": "OR",
    "not": "NOT",
    "true": "TRUE",
    "false": "FALSE",
    "readln": "READLN",
    "writeln": "WRITELN",
}

# Tokens que o parser reconhece
tokens = [
    "ID",
    "NUMBER",
    "STRING_LITERAL",
    "PLUS",
    "MINUS",
    "TIMES",
    "ASSIGN",
    "EQ",
    "NE",
    "LT",
    "LE",
    "GT",
    "GE",
    "SEMI",
    "COLON",
    "COMMA",
    "DOT",
    "RANGE",
    "LPAREN",
    "RPAREN",
    "LBRACKET",
    "RBRACKET",
] + list(reserved.values())

# Tokens capturados por um regex
t_ASSIGN = r":="
t_RANGE = r"\.\."
t_LE = r"<="
t_GE = r">="
t_NE = r"<>"
t_LT = r"<"
t_GT = r">"
t_EQ = r"="
t_PLUS = r"\+"
t_MINUS = r"-"
t_TIMES = r"\*"
t_SEMI = r";"
t_COLON = r":"
t_COMMA = r","
t_DOT = r"\."
t_LPAREN = r"\("
t_RPAREN = r"\)"
t_LBRACKET = r"\["
t_RBRACKET = r"\]"

# espaços e tabs nao interessam
t_ignore = " \t\r"


# comentarios ignorados (relevante, no entanto, contagem de linha em caso de erro)
def t_COMMENT(t):
    r"\{[^}]*\}|\(\*(.|\n)*?\*\)|//.*"
    t.lexer.lineno += t.value.count("\n")


# guardar apenas conteudo das strings
def t_STRING_LITERAL(t):
    r"'([^']|'')*'"
    t.value = t.value[1:-1].replace("''", "'")
    return t


# Numeros inteiros sao convertidos para int
def t_NUMBER(t):
    r"\d+"
    t.value = int(t.value)
    return t


# IDs sao convertidos para minusculas e verifica-se se sao palavras reservadas
def t_ID(t):
    r"[A-Za-z_][A-Za-z0-9_]*"
    value = t.value.lower()
    t.type = reserved.get(value, "ID")
    t.value = value
    return t


# Mantem a linha correta para erros
def t_newline(t):
    r"\n+"
    t.lexer.lineno += len(t.value)


# Qualquer caracter desconhecido para aqui
def t_error(t):
    raise LexicalError(
        f"Caracter inesperado {t.value[0]!r} na linha {t.lexer.lineno}"
    )


def build_lexer(**kwargs):
    return lex.lex(**kwargs)



def tokenize(source: str):
    lexer = build_lexer()
    lexer.input(source)
    return list(iter(lexer.token, None))
