from __future__ import annotations

import ply.yacc as yacc

from . import ast_nodes as ast
from .errors import ParseError
from .lexer import build_lexer, tokens


# Precedencia e associatividade dos operadores, da menor para a maior
precedence = (
    ("nonassoc", "THENX"),
    ("nonassoc", "ELSE"),
    ("left", "OR"),
    ("left", "AND"),
    ("right", "NOT"),
    ("nonassoc", "EQ", "NE", "LT", "LE", "GT", "GE"),
    ("left", "PLUS", "MINUS"),
    ("left", "TIMES", "DIV", "MOD"),
    ("right", "UMINUS"),
)


# program Nome; bloco
def p_program(p):
    "program : PROGRAM ID SEMI block DOT"
    p[0] = ast.Program(p[2], p[4])


# Um bloco junta as declaracoes das variaveis e o begin/end 
def p_block(p):
    "block : declarations compound_statement"
    p[0] = ast.Block(p[1], p[2])


# Caso em que existe var.
def p_declarations_var(p):
    "declarations : VAR declaration_list"
    p[0] = p[2]


# Programas sem declaracoes tambem sao aceites
def p_declarations_empty(p):
    "declarations : empty"
    p[0] = []


# Acrescenta mais uma decl a lista
def p_declaration_list_many(p):
    "declaration_list : declaration_list var_decl"
    p[0] = p[1] + [p[2]]


# Comeca uma lista de declaracoes
def p_declaration_list_one(p):
    "declaration_list : var_decl"
    p[0] = [p[1]]


# Declaracao do tipo x, y: integer;
def p_var_decl(p):
    "var_decl : id_list COLON type_spec SEMI"
    p[0] = ast.VarDecl(p[1], p[3])


# Junta nomes separados por virgula.
def p_id_list_many(p):
    "id_list : id_list COMMA ID"
    p[0] = p[1] + [p[3]]


# Lista de nomes com um unico identificador.
def p_id_list_one(p):
    "id_list : ID"
    p[0] = [p[1]]


# Tipos simples suportados.
def p_type_spec_scalar(p):
    """type_spec : INTEGER_TYPE
                 | BOOLEAN_TYPE"""
    name_by_token = {
        "INTEGER_TYPE": "integer",
        "BOOLEAN_TYPE": "boolean",
    }
    p[0] = ast.ScalarType(name_by_token[p.slice[1].type])


# Tipo array[li..ls] de tipo tal
def p_type_spec_array(p):
    "type_spec : ARRAY LBRACKET NUMBER RANGE NUMBER RBRACKET OF type_spec"
    p[0] = ast.ArrayType(p[3], p[5], p[8])


# Bloco begin/end
def p_compound_statement(p):
    "compound_statement : BEGIN optional_statement_list END"
    p[0] = ast.Compound(p[2])


# O begin/end pode ter instrucoes ou estar vazio.
def p_optional_statement_list(p):
    """optional_statement_list : statement_list
                               | empty"""
    p[0] = p[1] or []


# Acrescenta uma instrucao depois de ponto e virgula.
def p_statement_list_many(p):
    "statement_list : statement_list SEMI statement"
    if isinstance(p[3], ast.NoOp):
        p[0] = p[1]
    else:
        p[0] = p[1] + [p[3]]


# Comeca uma lista de instrucoes.
def p_statement_list_one(p):
    "statement_list : statement"
    p[0] = [] if isinstance(p[1], ast.NoOp) else [p[1]]


# Encaminha cada tipo de instrucao para o no AST certo.
def p_statement(p):
    """statement : assignment
                 | procedure_call
                 | compound_statement
                 | if_statement
                 | while_statement
                 | for_statement
                 | empty"""
    p[0] = p[1] if p[1] is not None else ast.NoOp()


# Atribuicao: variavel := expressao.
def p_assignment(p):
    "assignment : variable ASSIGN expression"
    p[0] = ast.Assign(p[1], p[3])


# Variavel simples.
def p_variable_name(p):
    "variable : ID"
    p[0] = ast.Variable(p[1])


# Acesso a array, como a[i].
def p_variable_array(p):
    "variable : ID LBRACKET expression RBRACKET"
    p[0] = ast.ArrayAccess(p[1], p[3])


# Chamadas suportadas: readln e writeln
def p_procedure_call_named(p):
    """procedure_call : READLN LPAREN argument_list_opt RPAREN
                      | WRITELN LPAREN argument_list_opt RPAREN"""
    p[0] = ast.ProcedureCall(p.slice[1].type.lower(), p[3])


# If sem else; %prec resolve a associacao do else (dangling-else)
def p_if_statement(p):
    "if_statement : IF expression THEN statement %prec THENX"
    p[0] = ast.If(p[2], p[4], None)


# If com ramo else.
def p_if_statement_else(p):
    "if_statement : IF expression THEN statement ELSE statement"
    p[0] = ast.If(p[2], p[4], p[6])


# Ciclo while.
def p_while_statement(p):
    "while_statement : WHILE expression DO statement"
    p[0] = ast.While(p[2], p[4])


# Ciclo for crescente: for i := a to b do.
def p_for_statement(p):
    "for_statement : FOR ID ASSIGN expression TO expression DO statement"
    p[0] = ast.For(p[2], p[4], p[6], p[8])


# Argumentos opcionais nas chamadas.
def p_argument_list_opt(p):
    """argument_list_opt : argument_list
                         | empty"""
    p[0] = p[1] or []


# Acrescenta mais um argumento separado por virgula.
def p_argument_list_many(p):
    "argument_list : argument_list COMMA expression"
    p[0] = p[1] + [p[3]]


# Lista de argumentos com um elemento.
def p_argument_list_one(p):
    "argument_list : expression"
    p[0] = [p[1]]


# Operacoes binarias: aritmeticas, relacionais e booleanas.
def p_expression_binary(p):
    """expression : expression PLUS expression
                  | expression MINUS expression
                  | expression TIMES expression
                  | expression DIV expression
                  | expression MOD expression
                  | expression AND expression
                  | expression OR expression
                  | expression EQ expression
                  | expression NE expression
                  | expression LT expression
                  | expression LE expression
                  | expression GT expression
                  | expression GE expression"""
    p[0] = ast.BinaryOp(p[1], p.slice[2].type.lower(), p[3])


# Operacoes unarias: menos e not.
def p_expression_unary(p):
    """expression : MINUS expression %prec UMINUS
                  | NOT expression"""
    p[0] = ast.UnaryOp(p.slice[1].type.lower(), p[2])


# Parenteses so devolvem a expressao de dentro.
def p_expression_group(p):
    "expression : LPAREN expression RPAREN"
    p[0] = p[2]


# Literal inteiro.
def p_expression_literal_number(p):
    "expression : NUMBER"
    p[0] = ast.Literal(p[1], "integer")


# Literal string para writeln.
def p_expression_literal_string(p):
    "expression : STRING_LITERAL"
    p[0] = ast.Literal(p[1], "string")


# Literais booleanos.
def p_expression_literal_bool(p):
    """expression : TRUE
                  | FALSE"""
    p[0] = ast.Literal(p.slice[1].type == "TRUE", "boolean")


# Uma variavel tambem e uma expressao.
def p_expression_variable(p):
    "expression : variable"
    p[0] = p[1]


# Producao vazia para partes opcionais.
def p_empty(p):
    "empty :"
    p[0] = None


# Erros de sintaxe tratados aqui
def p_error(p):
    if p is None:
        raise ParseError("Erro de sintaxe: fim inesperado do ficheiro")
    raise ParseError(
        f"Erro de sintaxe na linha {p.lineno}: token {p.type} ({p.value!r})"
    )


def build_parser(**kwargs):
    return yacc.yacc(start="program", write_tables=False, debug=False, **kwargs)


def parse(source: str) -> ast.Program:
    lexer = build_lexer()
    parser = build_parser()
    return parser.parse(source, lexer=lexer)
