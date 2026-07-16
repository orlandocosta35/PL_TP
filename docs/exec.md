Para gerar código para a VM diretamente no terminal:

```bash
.venv/bin/python -m compilador examples/fatorial.pas
```

Para escrever o resultado num ficheiro:

```bash
.venv/bin/python -m compilador examples/fatorial.pas -o out/fatorial.vm
```

As opções de debug permitem observar fases isoladas:

```bash
.venv/bin/python -m compilador examples/fatorial.pas --tokens
.venv/bin/python -m compilador examples/fatorial.pas --ast
```