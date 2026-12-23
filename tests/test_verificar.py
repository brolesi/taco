"""Testes do verificador único (terminal, CI e hook do Claude Code)."""

import pytest

from scripts import verificar


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(verificar, "RAIZ", tmp_path)
    verificar._git("init", "-q")
    (tmp_path / "a.py").write_text("x = 1\n")
    return tmp_path


def _simular(monkeypatch, codigo):
    chamadas = []

    def falso(args):
        chamadas.append(args)
        return codigo, "detalhe do erro"

    monkeypatch.setattr(verificar, "_rodar", falso)
    return chamadas


def test_codigo_de_saida(monkeypatch, capsys):
    _simular(monkeypatch, 0)
    assert verificar.main([]) == 0
    _simular(monkeypatch, 1)
    assert verificar.main([]) == 1
    assert "detalhe do erro" in capsys.readouterr().out


def test_hook_bloqueia_falha_uma_vez_por_conteudo(repo, monkeypatch, capsys):
    chamadas = _simular(monkeypatch, 1)
    assert verificar.main(["--hook"]) == 2
    assert "detalhe do erro" in capsys.readouterr().err
    # Mesmo conteúdo: não roda de novo nem prende o Claude em laço.
    chamadas.clear()
    assert verificar.main(["--hook"]) == 0
    assert chamadas == []
    # Conteúdo novo volta a ser verificado, inclusive arquivo ainda não versionado.
    (repo / "b.py").write_text("y = 2\n")
    assert verificar.main(["--hook"]) == 2


def test_rodar_propaga_codigo_e_saida():
    codigo, saida = verificar._rodar(["ruff", "--opcao-inexistente"])
    assert codigo != 0
    assert "opcao-inexistente" in saida
