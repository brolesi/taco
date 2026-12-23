"""Gera a TACO como dado aberto interligado (RDF, em Turtle).

Publicado em ``taco.ttl`` pelo ``scripts/build_static_api.py``. O vocabulário sai
do ``datapackage.json``: cada coluna de nutriente vira uma propriedade, com a
unidade (``unit``), a substância no ChEBI (``rdfType``) e o tagname INFOODS
(``infoods``) declarados lá.
"""

from __future__ import annotations

import csv
import json
import unicodedata
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[1]
RDF_NOME = "taco.ttl"
SITE = "https://brolesi.github.io/taco/"

UNIDADES = {
    "%": "PERCENT",
    "g": "GM",
    "mg": "MilliGM",
    "µg": "MicroGM",
    "kcal": "KiloCAL",
    "kJ": "KiloJ",
}

# URIs com "#": todas resolvem para este mesmo arquivo, sem servidor.
CABECALHO = """@prefix taco: <{site}{arquivo}#> .
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix qudt: <http://qudt.org/schema/qudt/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix unit: <http://qudt.org/vocab/unit/> .

<{site}{arquivo}> a dcat:Dataset ;
  dcterms:title {titulo}@pt ;
  dcterms:description {descricao}@pt ;
  dcterms:source <https://www.nepa.unicamp.br/taco/> ;
  dcterms:identifier <{doi}> ;
  owl:versionInfo {versao} .

taco:Alimento a owl:Class ;
  rdfs:label "Alimento"@pt ;
  rdfs:subClassOf <http://purl.obolibrary.org/obo/FOODON_00001002> .
"""

DESCRICAO = (
    "TACO 4ª edição (NEPA/UNICAMP). Valores por 100 g de parte comestível; 0.00001 representa "
    "traço (Tr), e nutriente não analisado não tem tripla. Dados de NEPA/UNICAMP; consulte a "
    "fonte primária para os termos de uso."
)


def slug(texto: str) -> str:
    """'Bebidas (alcoólicas e não alcoólicas)' -> 'bebidas-alcoolicas-e-nao-alcoolicas'."""
    limpo = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in limpo).split())


def _texto(valor: str) -> str:
    # Os escapes de string do JSON são um subconjunto dos do Turtle.
    return json.dumps(valor, ensure_ascii=False)


def _propriedade(campo: dict) -> str:
    linhas = [f"taco:{campo['name']} a owl:DatatypeProperty", "rdfs:domain taco:Alimento"]
    linhas.append(f"rdfs:label {_texto(campo['description'])}@pt")
    if "unit" in campo:
        linhas.append(f"qudt:hasUnit unit:{UNIDADES[campo['unit']]}")
    if "infoods" in campo:
        linhas.append(f"skos:notation {_texto(campo['infoods'])}")
    if "rdfType" in campo:
        linhas.append(f"dcterms:subject <{campo['rdfType']}>")
    return " ;\n  ".join(linhas) + " .\n"


def gerar_rdf(raiz: Path = RAIZ_PROJETO) -> str:
    """Devolve as três tabelas da TACO em Turtle."""
    pacote = json.loads((raiz / "datapackage.json").read_text(encoding="utf-8"))
    blocos = [
        CABECALHO.format(
            site=SITE,
            arquivo=RDF_NOME,
            titulo=_texto("TACO - Tabela Brasileira de Composição de Alimentos"),
            descricao=_texto(DESCRICAO),
            doi=pacote["id"],
            versao=_texto(pacote["version"]),
        )
    ]
    propriedades: list[str] = []
    categorias: dict[str, None] = {}
    alimentos: dict[str, list[str]] = {}

    # A POF fica de fora: seus códigos de alimento não são os da TACO.
    for recurso in (r for r in pacote["resources"] if r["name"].startswith("taco_")):
        campos = [
            c
            for c in recurso["schema"]["fields"]
            if c["name"] not in {"numero_alimento", "descricao", "categoria"}
        ]
        propriedades += [_propriedade(c) for c in campos]
        with (raiz / recurso["path"]).open(encoding="utf-8", newline="") as arquivo:
            for linha in csv.DictReader(arquivo):
                numero, categoria = linha["numero_alimento"], linha["categoria"]
                if numero not in alimentos:
                    categorias[categoria] = None
                    alimentos[numero] = [
                        f"taco:alimento-{numero} a taco:Alimento",
                        f"dcterms:identifier {numero}",
                        f"rdfs:label {_texto(linha['descricao'])}@pt",
                        f"dcterms:subject taco:categoria-{slug(categoria)}",
                        f"rdfs:seeAlso <{SITE}foods/{numero}.json>",
                    ]
                for campo in campos:
                    valor = linha[campo["name"]]
                    if valor:
                        # 5 casas, como na API: preserva o traço (1e-05).
                        literal = (
                            f"{float(valor):.5f}"
                            if campo["type"] == "number"
                            else f"{_texto(valor)}@pt"
                        )
                        alimentos[numero].append(f"taco:{campo['name']} {literal}")

    blocos += propriedades
    blocos += [
        f"taco:categoria-{slug(c)} a skos:Concept ;\n  skos:prefLabel {_texto(c)}@pt .\n"
        for c in categorias
    ]
    blocos += [" ;\n  ".join(linhas) + " .\n" for linhas in alimentos.values()]
    return "\n".join(blocos)
