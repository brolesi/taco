"""Testes do gerador da API estática (GitHub Pages)."""

import json
import zipfile

from rdflib import RDF, RDFS, Graph, Literal, URIRef
from rdflib.namespace import DCTERMS

from api.main import API_VERSION, get_food, get_food_substitutes
from scripts.build_rdf import gerar_rdf, slug
from scripts.build_static_api import ZIP_NOME, construir


def test_slug():
    assert slug("Bebidas (alcoólicas e não alcoólicas)") == "bebidas-alcoolicas-e-nao-alcoolicas"
    assert slug("Cereais e derivados") == "cereais-e-derivados"


def test_site_estatico_reflete_a_api(tmp_path):
    total = construir(tmp_path)
    assert total > 2000

    # O JSON estático tem de ser idêntico ao que a API dinâmica devolve: as
    # duas saem da mesma função, e este teste é o que garante que continuem.
    estatico = json.loads((tmp_path / "foods" / "561.json").read_text(encoding="utf-8"))
    assert estatico == json.loads(json.dumps(get_food(561)))
    assert estatico["description"] == "Feijão, carioca, cozido"

    substitutos = (tmp_path / "foods" / "561" / "substitutes.json").read_text(encoding="utf-8")
    assert json.loads(substitutos) == get_food_substitutes(561)
    assert (tmp_path / "taco.ttl").read_text(encoding="utf-8") == gerar_rdf()

    indice = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert indice["version"] == API_VERSION
    assert indice["total_foods"] == 597

    medidas = json.loads((tmp_path / "measures" / "index.json").read_text(encoding="utf-8"))
    assert medidas["total"] == 1119

    # O zip traz o site inteiro (menos ele mesmo), para hospedar uma cópia.
    with zipfile.ZipFile(tmp_path / ZIP_NOME) as zf:
        nomes = {n for n in zf.namelist() if not n.endswith("/")}  # sem entradas de pasta
    assert {"index.html", "foods/561.json", "api.dc.html"} <= nomes
    assert ZIP_NOME not in nomes
    assert len(nomes) == total - 1

    # NaN não é JSON válido; nutriente ausente tem de virar null.
    bruto = (tmp_path / "foods" / "1.json").read_text(encoding="utf-8")
    assert "NaN" not in bruto
    assert json.loads(bruto)["cholesterol_mg"] is None

    # Sem isto o GitHub Pages roda Jekyll e some com diretórios "_".
    assert (tmp_path / ".nojekyll").is_file()
    assert (tmp_path / "index.html").is_file()


def test_rdf_e_turtle_valido_e_fiel_aos_dados():
    g = Graph().parse(data=gerar_rdf(), format="turtle")
    taco = "https://brolesi.github.io/taco/taco.ttl#"
    feijao = URIRef(taco + "alimento-561")
    assert len(set(g.subjects(RDF.type, URIRef(taco + "Alimento")))) == 597
    assert g.value(feijao, RDFS.label) == Literal("Feijão, carioca, cozido", lang="pt")
    assert float(g.value(feijao, URIRef(taco + "ferro_mg"))) == get_food(561)["iron_mg"]

    # Traço continua distinto de zero, e não analisado não vira tripla.
    arroz = URIRef(taco + "alimento-1")
    assert float(g.value(arroz, URIRef(taco + "riboflavina_mg"))) == 1e-5
    assert g.value(arroz, URIRef(taco + "colesterol_mg")) is None

    # As três tabelas caem no mesmo alimento, e o nutriente aponta para o ChEBI.
    pastel = URIRef(taco + "alimento-56")
    for coluna in ("proteina_g", "saturados_g", "triptofano_g"):
        assert g.value(pastel, URIRef(taco + coluna)) is not None
    ferro = g.value(URIRef(taco + "ferro_mg"), DCTERMS.subject)
    assert ferro == URIRef("http://purl.obolibrary.org/obo/CHEBI_18248")
