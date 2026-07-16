# Relatório Técnico - Compilador para Pascal

Realizado por: Orlando Daneil Venda da Costa A104255

## 1. Introdução

Este relatório descreve a implementação de um compilador para um subconjunto da
linguagem Pascal, desenvolvido no âmbito da unidade curricular de Processamento
de Linguagens. O compilador recebe código Pascal e gera diretamente código
textual para a máquina virtual disponibilizada na UC. A AST é usada como
representação interna, não existindo uma fase intermédia adicional entre a AST
e o código da VM.

O trabalho está dividido em quatro fases principais: análise léxica, análise
sintática, análise semântica e geração de código. Cada fase está implementada
num módulo próprio e recebe o resultado produzido pela fase anterior.

### 1.1. Ferramentas utilizadas

- `ply.lex`, para construção do analisador léxico;
- `ply.yacc`, para construção do parser LALR(1);

## 2. Subconjunto suportado

O compilador suporta as construções necessárias para processar os quatro
primeiros exemplos do enunciado:

- estrutura `program`, secção opcional `var` e bloco `begin ... end`;
- tipos `integer` e `boolean`;
- arrays unidimensionais com limites numéricos e elementos escalares;
- atribuições a variáveis e elementos de arrays;
- operadores aritméticos `+`, `-`, `*`, `div` e `mod`;
- operadores relacionais `=`, `<>`, `<`, `<=`, `>` e `>=`;
- operadores booleanos `and`, `or` e `not`;
- instruções `if ... then ... else`, `while` e `for ... to ... do`;
- chamadas aos procedimentos predefinidos `readln(...)` e `writeln(...)`;
- literais de texto, usados principalmente nos argumentos de `writeln`;
- comentários delimitados por `{ ... }`, `(* ... *)` e comentários `//`.

Não são suportados subprogramas definidos pelo utilizador, variáveis do tipo
`string`, `for ... downto`, arrays multidimensionais, números reais, `case`,
`repeat` ou outros elementos não necessários aos exemplos implementados.

## 3. Arquitetura geral

O fluxo de dados do compilador é o seguinte:

```text
código Pascal -> Lexer -> Parser -> AST
                                  |-> SemanticAnalyzer -> tabela de símbolos
                                  |                         |
                                  +-------------------------+-> CodeGenerator -> código VM
```

O `SemanticAnalyzer` percorre a AST e produz uma tabela de símbolos. O
`CodeGenerator` recebe os dois resultados: percorre a AST para saber que código
deve gerar e consulta os símbolos para conhecer os nomes e tipos declarados.

| Módulo | Ficheiro | Responsabilidade |
|---|---|---|
| Léxico | `lexer.py` | Converte o texto numa sequência de tokens |
| Sintático | `parser.py` | Valida a gramática e constrói a AST |
| AST | `ast_nodes.py` | Define os nós da árvore de sintaxe abstrata |
| Semântico | `semantic.py` | Valida nomes e tipos e cria a tabela de símbolos |
| Geração | `codegen.py` | Traduz a AST e os símbolos para instruções da VM |

A função que resume o pipeline usado nos testes é:

```python
def compile_source(source: str) -> str:
    program = parse(source)
    symbols = SemanticAnalyzer().analyze(program)
    return CodeGenerator(symbols).generate(program)
```

O codegen assume que a análise semântica terminou sem erros. Por isso, não volta
a validar a compatibilidade dos tipos, embora consulte os tipos para escolher
algumas instruções da VM.

## 4. Análise léxica

O lexer está implementado com `ply.lex` em `lexer.py`. O parser pede-lhe um
token de cada vez, pela ordem em que os elementos aparecem no ficheiro fonte.
Cada token possui, entre outros campos, um tipo, um valor e um número de linha.

### 4.1. Palavras reservadas e identificadores

Os identificadores e as palavras reservadas são inicialmente reconhecidos pela
mesma função:

```python
def t_ID(t):
    r"[A-Za-z_][A-Za-z0-9_]*"
    value = t.value.lower()
    t.type = reserved.get(value, "ID")
    t.value = value
    return t
```

O valor é convertido para minúsculas porque Pascal não distingue maiúsculas de
minúsculas. Depois, o dicionário `reserved` determina se o texto representa uma
palavra reservada, como `begin` ou `while`, ou um identificador normal. Por
exemplo, `while` produz um token `WHILE`, enquanto `contador` produz um token
`ID` com o valor `"contador"`.

### 4.2. Números, strings, comentários e linhas

- `t_NUMBER` reconhece algarismos e converte imediatamente o valor para `int`;
- `t_STRING_LITERAL` remove as plicas exteriores e converte `''` numa plica;
- `t_COMMENT` descarta os comentários e conta as mudanças de linha internas;
- `t_newline` atualiza `lineno`, mesmo sem devolver um token ao parser;
- espaços e tabs são ignorados por `t_ignore`.

As regras simples, como `t_PLUS`, `t_ASSIGN` e `t_SEMI`, são expressões
regulares associadas diretamente aos respetivos tipos de token.

### 4.3. Erros léxicos

Se nenhum token reconhecer o carácter atual, o PLY chama `t_error`, que lança
uma `LexicalError` com o carácter inesperado e a linha onde ocorreu:

```python
def t_error(t):
    raise LexicalError(
        f"Caracter inesperado {t.value[0]!r} na linha {t.lexer.lineno}"
    )
```

## 5. Análise sintática

O parser está implementado com `ply.yacc` em `parser.py` e usa análise
ascendente, ou *bottom-up*. Durante `build_parser()`, o PLY lê as produções
escritas nas docstrings das funções cujo nome começa por `p_` e constrói as
tabelas usadas pelo parser.

Durante o parsing, o PLY alterna principalmente entre duas operações:

- *shift*: consome e põe na stack o próximo token;
- *reduce*: substitui os símbolos de uma produção completa pelo seu resultado.

As ações `p_*` constroem a AST de baixo para cima. `p[1]`, `p[2]` e os índices
seguintes correspondem aos símbolos do lado direito da produção. `p[0]` recebe
o resultado da redução.

Por exemplo:

```python
def p_assignment(p):
    "assignment : variable ASSIGN expression"
    p[0] = ast.Assign(p[1], p[3])
```

Aqui, `p[1]` é o alvo, `p[2]` é o token `ASSIGN` e `p[3]` é a expressão. O
token `:=` é necessário para reconhecer a sintaxe, mas não precisa de ser
guardado na AST.

### 5.1. Precedência e associatividade

Os operadores partilham produções recursivas e são desambiguados pela tabela
`precedence`. Os grupos aparecem da menor para a maior precedência:

```python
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
```

`left` agrupa operadores da esquerda para a direita, `right` agrupa da direita
para a esquerda e `nonassoc` impede o encadeamento de operadores do mesmo grupo.
Assim, `10 - 3 - 2` representa `(10 - 3) - 2`, enquanto `a < b < c` é rejeitado.

`UMINUS` é um marcador fictício usado por `%prec UMINUS` para dar ao menos
unário uma precedência superior à subtração binária. Não é produzido pelo
lexer.

`THENX` também é fictício. A regra do `if` sem `else` recebe precedência
inferior à de `ELSE`. Perante um conflito, o parser continua a ler o `ELSE` e
associa-o ao `if` sem `else` mais próximo, resolvendo o problema do *dangling
else*.

### 5.2. Listas, produções vazias e parênteses

As listas de declarações, identificadores, instruções e argumentos usam uma
produção base e uma produção recursiva. Por exemplo:

```python
def p_id_list_one(p):
    "id_list : ID"
    p[0] = [p[1]]

def p_id_list_many(p):
    "id_list : id_list COMMA ID"
    p[0] = p[1] + [p[3]]
```

A produção `empty` representa elementos opcionais. Quando uma instrução vazia
é reconhecida, `p_statement` cria um `NoOp`. As listas filtram esse nó para que
um ponto e vírgula imediatamente antes de `end` não introduza uma instrução
inútil na AST.

Os parênteses não precisam de um nó próprio:

```python
def p_expression_group(p):
    "expression : LPAREN expression RPAREN"
    p[0] = p[2]
```

A estrutura da árvore resultante já conserva o agrupamento pedido pelos
parênteses.

### 5.3. Tipos recursivos

A produção dos arrays termina em `OF type_spec`. Isto permite reutilizar a
definição geral de tipo como tipo dos elementos:

```text
type_spec -> ScalarType
type_spec -> ArrayType(..., element_type=type_spec)
```

O caso base é `ScalarType("integer")` ou `ScalarType("boolean")`. Esta estrutura
também consegue representar arrays de arrays, embora o codegen atual não
implemente corretamente a sua alocação. Na prática, o backend suporta apenas
arrays unidimensionais de elementos escalares.

### 5.4. Erros sintáticos

`p_error` distingue duas situações. Se `p is None`, o ficheiro terminou quando
o parser ainda esperava mais símbolos. Caso contrário, `p` é o token inesperado
e o erro inclui o seu tipo, valor e linha.

## 6. Árvore de sintaxe abstrata

Os nós da AST estão definidos em `ast_nodes.py` através de `dataclasses`. São
essencialmente estruturas de dados; a única propriedade calculada é
`ArrayType.size`, que devolve `upper - lower + 1`.

As categorias principais são:

- `TypeSpec`: `ScalarType` e `ArrayType`;
- `Statement`: `Compound`, `Assign`, `ProcedureCall`, `If`, `While`, `For` e
  `NoOp`;
- `Expression`: `Literal`, `Variable`, `ArrayAccess`, `UnaryOp` e `BinaryOp`.

Por exemplo, `x := 2 + 3 * 4` produz um `Assign` cujo valor é um `BinaryOp`
`plus`. O ramo direito desse nó é outro `BinaryOp`, desta vez `times`. Esta
forma da árvore conserva a precedência decidida pelo parser.

## 7. Análise semântica

O `SemanticAnalyzer` recebe a AST já construída. O seu construtor cria uma
tabela vazia com o tipo `dict[str, Symbol]`. Depois, `analyze()` chama
`_visit_block()`.

`_visit_block()` executa duas etapas pela ordem seguinte:

1. percorre `block.declarations` e chama `_declare_vars()`;
2. percorre o corpo através de `_visit_statement(block.compound)`.

Esta ordem garante que todas as variáveis declaradas estão na tabela quando as
instruções começam a ser validadas.

### 7.1. Tabela de símbolos

Cada entrada guarda apenas o nome e o tipo declarado:

```python
@dataclass(frozen=True)
class Symbol:
    name: str
    type_spec: ast.TypeSpec
```

A tabela não guarda endereços da VM. Os endereços globais são atribuídos mais
tarde pelo codegen. `readln` e `writeln` são procedimentos predefinidos tratados
diretamente e não aparecem na tabela.

### 7.2. Declarações e tipos

`_declare_vars()` valida primeiro o tipo da declaração. Depois, insere cada nome
na tabela e rejeita declarações duplicadas.

`_validate_type()` confirma que um tipo escalar é `integer` ou `boolean`. Para
um array, confirma que `lower <= upper` e valida recursivamente o tipo dos
elementos. A recursividade termina ao encontrar um tipo escalar.

### 7.3. Instruções e inferência de expressões

`_visit_statement()` usa `isinstance` para distinguir cada classe de instrução:

- numa atribuição, infere o tipo do alvo e do valor e exige tipos iguais;
- num `if` ou `while`, exige uma condição booleana;
- num `for`, exige uma variável de controlo e dois limites inteiros;
- num `Compound`, visita os filhos pela ordem em que aparecem;
- numa chamada, aplica as regras próprias de `readln` ou `writeln`.

`_infer_expr()` devolve o tipo produzido por uma expressão. Para operações
binárias, delega em `_infer_binary()`:

- aritmética exige dois inteiros e produz um inteiro;
- `and` e `or` exigem dois booleanos e produzem um booleano;
- `eq` e `ne` exigem dois escalares do mesmo tipo e produzem um booleano;
- comparações de ordem exigem dois inteiros e produzem um booleano.

`_infer_array_access()` confirma que o nome corresponde a um array, exige um
índice inteiro e devolve o tipo dos elementos.

`_require_type()` compara um tipo real com um tipo fixo esperado.
`_require_same_type()` compara dois tipos variáveis e exige que sejam iguais.
`_require_scalar()` impede que um array completo seja usado onde é esperado um
valor simples.

### 7.4. Chamadas predefinidas

`writeln` aceita valores escalares. `readln` aceita apenas uma `Variable` ou um
`ArrayAccess`, porque precisa de um destino onde guardar o valor lido. Os dois
procedimentos rejeitam arrays completos sem índice.

O analisador interrompe o processo no primeiro erro e lança `SemanticError`.
Não existe acumulação de vários erros semânticos na mesma execução.

## 8. Geração de código

O `CodeGenerator` recebe a tabela de símbolos no construtor e a AST através de
`generate(program)`. A AST indica as operações a gerar; os símbolos permitem
criar os slots das variáveis.

### 8.1. Slots e memória global

`_assign_slots()` percorre os símbolos e atribui índices globais sequenciais:

```text
primeira variável -> gp[0]
segunda variável  -> gp[1]
terceira variável -> gp[2]
```

Um `Slot` guarda o nome, o tipo e esse índice global. Antes de `start`, o
codegen emite um `pushi 0` por variável para reservar as posições globais.

Nas variáveis escalares, o slot contém diretamente o valor. Nos arrays, o slot
global guarda o endereço da heap devolvido por `allocn`:

```vm
pushi 5
allocn
storeg 0
```

Neste exemplo, `gp[0]` guarda o endereço de um bloco com cinco posições.

### 8.2. Índices de arrays

A VM usa índices iniciados em zero, enquanto o array Pascal pode começar noutro
limite não negativo. `_array_index()` gera o índice e subtrai o limite inferior:

```text
índice_VM = índice_Pascal - limite_inferior
```

Depois, `loadn` lê um elemento e `storen` guarda um elemento. O compilador não
gera verificações de limites em tempo de execução.

### 8.3. Expressões e pilha

`_expr()` percorre recursivamente os nós das expressões. Numa operação binária,
gera primeiro o operando esquerdo, depois o direito e, por fim, o opcode. Os dois
valores ficam na pilha antes da operação.

Por exemplo, `2 + 3` gera:

```vm
pushi 2
pushi 3
add
```

O menos unário é gerado multiplicando o operando por `-1`. O operador `not` é
traduzido diretamente para o opcode `not`.

### 8.4. Controlo de fluxo e labels

`label()` usa um contador para criar nomes únicos. `if`, `while` e `for` usam
esses nomes nos opcodes `jz` e `jump`. Isto impede colisões quando existem
estruturas de controlo aninhadas.

No `while`, a condição é gerada no início de cada iteração. Se produzir zero,
`jz` salta para a label final; caso contrário, o corpo é executado e um `jump`
regressa à condição.

### 8.5. Entrada e saída

`readln` gera `read`, converte o texto recebido através de `atoi` e guarda o
resultado com `storeg` ou `storen`.

Em `writeln`, `_write_opcode()` consulta o tipo estático de cada argumento em
tempo de compilação. Literais de texto usam `writes`; inteiros e booleanos usam
`writei`. Depois dos argumentos, é emitido `writeln` para terminar a linha.

## 9. Execução e testes


A suite contém 16 testes que cobrem o lexer, a precedência do parser, geração de
código para `if`, `while`, `for` e arrays, além de erros semânticos como variável
não declarada, atribuição incompatível, condição inválida, índice não inteiro,
array sem índice e argumento inválido de `readln`.

Os quatro primeiros programas do enunciado também foram compilados e executados
manualmente na VM:

| Exemplo | Construções principais | Resultado |
|---|---|---|
| Hello World | literal de texto e `writeln` | executado com sucesso |
| Fatorial | `for`, aritmética e entrada/saída | executado com sucesso |
| Número Primo | `while`, `if/else`, `and`, `div` e `mod` | executado com sucesso |
| Soma de Array | alocação, offset, `loadn` e `storen` | executado com sucesso |

Os testes automáticos verificam a compilação e o código produzido; a execução
real das instruções é confirmada pelos testes manuais na VM.

## 10. Limitações conhecidas

- Não existem funções nem procedimentos definidos pelo utilizador.
- Não existem variáveis do tipo `string`; apenas literais de texto.
- O parser representa arrays de arrays, mas o codegen só aloca e indexa
  corretamente arrays unidimensionais de elementos escalares.
- O limite superior do `for` é reavaliado em cada iteração. Isto pode divergir
  do comportamento do Pascal se uma variável usada nessa expressão for alterada
  dentro do ciclo.
- O analisador semântico não impede alterações à variável de controlo dentro do
  corpo de um `for`.
- Não são geradas verificações de limites de arrays nem de divisão por zero em
  runtime
- Os limites declarados dos arrays não aceitam números negativos na gramática
  atual.

## 11. Conclusão

O compilador implementa as fases obrigatórias de análise léxica, análise
sintática, análise semântica e geração direta de código para a VM. O subconjunto
suportado cobre as construções necessárias para compilar e executar os quatro
primeiros exemplos do enunciado.

A organização em módulos separa o reconhecimento de tokens, a construção da
AST, a validação de nomes e tipos e a emissão de instruções. Esta divisão também
permite testar cada fase isoladamente e localizar erros com maior facilidade.

As partes mais relevantes da implementação foram a resolução da precedência e
do *dangling else*, a construção recursiva da AST, a tabela de símbolos, a
atribuição de slots globais, a alocação de arrays na heap e o ajuste dos índices
Pascal para os índices da VM.

Como trabalho futuro, o compilador pode ser alargado com subprogramas, variáveis
de texto, arrays multidimensionais, `downto`, verificações em tempo de execução e
uma geração mais fiel dos limites dos ciclos `for`.
