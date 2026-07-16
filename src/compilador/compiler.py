from __future__ import annotations

import argparse
import pprint
import sys
from pathlib import Path

from .codegen import CodeGenerator
from .errors import CompilerError
from .lexer import tokenize
from .parser import parse
from .semantic import SemanticAnalyzer


def compile_source(source: str) -> str:
    program = parse(source)
    symbols = SemanticAnalyzer().analyze(program)
    return CodeGenerator(symbols).generate(program)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compilador")
    parser.add_argument("input", type=Path, help="Ficheiro de entrada")
    parser.add_argument("-o", "--output", type=Path, help="Ficheiro de saida")
    parser.add_argument("--tokens", action="store_true", help="Mostra tokens")
    parser.add_argument("--ast", action="store_true", help="Mostra AST")
    args = parser.parse_args(argv)

    try:
        source = args.input.read_text(encoding="utf-8")

        if args.tokens:
            for token in tokenize(source):
                print(f"{token.type:<15} {token.value!r} linha={token.lineno}")
            return 0

        program = parse(source)

        if args.ast:
            pprint.pp(program)
            return 0

        symbols = SemanticAnalyzer().analyze(program)
        generated = CodeGenerator(symbols).generate(program)
        # Com -o escreve em ficheiro e sem -o escreve no terminal
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(generated, encoding="utf-8")
        else:
            print(generated, end="")
        return 0
    except OSError as exc:
        print(f"Erro de ficheiro: {exc}", file=sys.stderr)
        return 1
    except CompilerError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

