"""Roda todas as verificações do projeto: as mesmas no terminal, no CI e no Claude Code.

python scripts/verificar.py          # tudo; sai com 1 se algo falhar
python scripts/verificar.py --hook   # hook Stop do Claude Code (.claude/settings.json)
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

VERIFICACOES = {
    "lint": ["ruff", "check", "."],
    "formatação": ["ruff", "format", "--check", "."],
    "esquema dos dados": ["frictionless", "validate", "datapackage.json"],
    "testes": ["pytest"],
}


def _rodar(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", *args],
        cwd=RAIZ,
        env={**os.environ, "PYTHONUTF8": "1"},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout


def verificar() -> tuple[bool, str]:
    """Roda as verificações em paralelo; devolve se passou e o relatório."""
    with ThreadPoolExecutor() as pool:
        resultados = list(pool.map(_rodar, VERIFICACOES.values()))
    linhas = []
    for nome, (codigo, saida) in zip(VERIFICACOES, resultados, strict=True):
        linhas.append(f"[{'ok' if codigo == 0 else 'FALHOU'}] {nome}")
        if codigo:
            linhas.append(saida)
    return all(codigo == 0 for codigo, _ in resultados), "\n".join(linhas)


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=RAIZ, capture_output=True, check=True, encoding="utf-8"
    ).stdout


def impressao_digital() -> str:
    """Hash do conteúdo do repositório (versionado ou novo, menos o ignorado)."""
    h = hashlib.sha256()
    for nome in sorted(set(_git("ls-files", "-z", "-co", "--exclude-standard").split("\0"))):
        caminho = RAIZ / nome
        if caminho.is_file():
            h.update(nome.encode() + b"\0" + hashlib.sha256(caminho.read_bytes()).digest())
    return h.hexdigest()


def hook() -> int:
    """Impede o Claude de encerrar com verificação falhando (código 2 = continue).

    Cada conteúdo é verificado uma única vez: turno sem mudança não custa nada, e
    uma falha que o Claude não consegue corrigir não vira laço infinito.
    """
    marca = RAIZ / _git("rev-parse", "--git-path", "taco-verificado").strip()
    atual = impressao_digital()
    if marca.is_file() and marca.read_text() == atual:
        return 0
    passou, relatorio = verificar()
    marca.write_text(atual)
    if passou:
        return 0
    print(relatorio, file=sys.stderr)
    return 2


def main(argv: list[str]) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")
    if "--hook" in argv:
        return hook()
    passou, relatorio = verificar()
    print(relatorio)
    return 0 if passou else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
