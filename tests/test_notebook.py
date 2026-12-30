"""Executa o notebook do Colab com os CSVs locais, sem rede."""

import io
import json
import urllib.request
from pathlib import Path

import pandas as pd
import pytest

from api.main import API_VERSION, SumRequest, get_food, sum_nutrients

RAIZ = Path(__file__).resolve().parent.parent
NOTEBOOK = RAIZ / "notebooks" / "taco_colab.ipynb"
URL_DADOS = f"https://raw.githubusercontent.com/brolesi/taco/v{API_VERSION}/data/processed"
URL_JSON = "https://brolesi.github.io/taco/foods/561.json"


def test_notebook_executa_e_soma_como_a_api(monkeypatch):
    monkeypatch.setenv("MPLBACKEND", "Agg")

    def urlopen_local(url):
        assert url == URL_JSON
        return io.BytesIO(json.dumps(get_food(561)).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen_local)

    celulas = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    codigos = [c for c in celulas if c["cell_type"] == "code"]
    assert not any(c["outputs"] for c in codigos), "commite o notebook sem as saídas"
    fontes = ["".join(c["source"]) for c in codigos]
    assert URL_DADOS in fontes[0], "a tag dos dados no notebook deve acompanhar API_VERSION"

    ns = {}
    for i, fonte in enumerate(fontes, 1):
        fonte = fonte.replace(URL_DADOS, (RAIZ / "data" / "processed").as_posix())
        exec(compile(fonte, f"{NOTEBOOK.name}, célula de código {i}", "exec"), ns)

    assert not ns["mais_ferro"].empty
    assert (ns["medidas"].loc[ns["arroz"] & ns["colher"], "quantidade_g"] > 0).any()

    # A refeição tem de dar o mesmo que POST /foods/sum. As colunas do CSV e os
    # campos da API têm nomes diferentes, mas a mesma ordem.
    itens = [{"id": i, "grams": g} for i, g in ns["refeicao"].items()]
    api = sum_nutrients(SumRequest(items=itens))
    for (_, linha), (campo, esperado) in zip(
        ns["total"].iterrows(), api["total_nutrients"].items(), strict=True
    ):
        assert linha["itens_sem_dado"] == api["missing_values"].get(campo, 0), campo
        if pd.notna(linha["total"]):
            assert linha["total"] == pytest.approx(esperado, abs=0.006), campo
