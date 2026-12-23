"""API REST para a Tabela Brasileira de Composição de Alimentos (TACO).

Serve os CSVs canônicos gerados por ``scripts/process_taco.py`` a partir da
planilha original da TACO (4ª edição, NEPA/UNICAMP). As colunas em português
(snake_case) dos CSVs são expostas com nomes de campo em inglês, mantendo o
contrato público da API.
"""

from __future__ import annotations

import math
import unicodedata
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, create_model

API_VERSION = "1.12.0"

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processed" / "taco"
POF_DIR = Path(__file__).resolve().parent.parent / "data" / "processed" / "pof"

# Casas decimais nas respostas. Cinco casas preservam o valor-traço (1e-5)
# e eliminam ruído de ponto flutuante dos valores médios do pipeline.
DECIMAL_PLACES = 5

# ---------------------------------------------------------------------------
# Mapeamento de colunas: CSV (pt-BR snake_case) -> campo da API (en)
# ---------------------------------------------------------------------------

COMPOSITION_COLUMNS = {
    "numero_alimento": "id",
    "categoria": "category",
    "descricao": "description",
    "base": "base_name",
    "preparo": "preparation",
    "qualificadores": "qualifiers",
    "umidade_pct": "moisture_pct",
    "energia_kcal": "energy_kcal",
    "energia_kj": "energy_kj",
    "proteina_g": "protein_g",
    "lipideos_g": "lipids_g",
    "colesterol_mg": "cholesterol_mg",
    "carboidrato_g": "carbohydrate_g",
    "fibra_g": "dietary_fiber_g",
    "cinzas_g": "ash_g",
    "calcio_mg": "calcium_mg",
    "magnesio_mg": "magnesium_mg",
    "manganes_mg": "manganese_mg",
    "fosforo_mg": "phosphorus_mg",
    "ferro_mg": "iron_mg",
    "sodio_mg": "sodium_mg",
    "potassio_mg": "potassium_mg",
    "cobre_mg": "copper_mg",
    "zinco_mg": "zinc_mg",
    "retinol_mcg": "retinol_mcg",
    "RE_mcg": "re_mcg",
    "RAE_mcg": "rae_mcg",
    "tiamina_mg": "thiamine_mg",
    "riboflavina_mg": "riboflavin_mg",
    "piridoxina_mg": "pyridoxine_mg",
    "niacina_mg": "niacin_mg",
    "vitamina_c_mg": "vitamin_c_mg",
}

FATTY_ACIDS_COLUMNS = {
    "numero_alimento": "id",
    "categoria": "category",
    "descricao": "description",
    "saturados_g": "saturated_g",
    "monoinsaturados_g": "monounsaturated_g",
    "poliinsaturados_g": "polyunsaturated_g",
    "c12_0_g": "c12_0_g",
    "c14_0_g": "c14_0_g",
    "c16_0_g": "c16_0_g",
    "c18_0_g": "c18_0_g",
    "c20_0_g": "c20_0_g",
    "c22_0_g": "c22_0_g",
    "c24_0_g": "c24_0_g",
    "c14_1_g": "c14_1_g",
    "c16_1_g": "c16_1_g",
    "c18_1_g": "c18_1_g",
    "c20_1_g": "c20_1_g",
    "c18_2n6_g": "c18_2_n6_g",
    "c18_3n3_g": "c18_3_n3_g",
    "c20_4_g": "c20_4_g",
    "c20_5_g": "epa_c20_5_g",
    "c22_5_g": "dpa_c22_5_g",
    "c22_6_g": "dha_c22_6_g",
    "c18_1t_g": "trans_c18_1_g",
    "c18_2t_g": "trans_c18_2_g",
}

AMINO_ACIDS_COLUMNS = {
    "numero_alimento": "id",
    "categoria": "category",
    "descricao": "description",
    "triptofano_g": "tryptophan_g",
    "treonina_g": "threonine_g",
    "isoleucina_g": "isoleucine_g",
    "leucina_g": "leucine_g",
    "lisina_g": "lysine_g",
    "metionina_g": "methionine_g",
    "cistina_g": "cystine_g",
    "fenilalanina_g": "phenylalanine_g",
    "tirosina_g": "tyrosine_g",
    "valina_g": "valine_g",
    "arginina_g": "arginine_g",
    "histidina_g": "histidine_g",
    "alanina_g": "alanine_g",
    "acido_aspartico_g": "aspartic_acid_g",
    "acido_glutamico_g": "glutamic_acid_g",
    "glicina_g": "glycine_g",
    "prolina_g": "proline_g",
    "serina_g": "serine_g",
}

# Valores Diários de Referência para adultos: Anexo II da IN 75/2020 (Anvisa),
# na unidade do campo da API. Ressalvas, no dicionário de dados: o carboidrato
# da TACO inclui a fibra (o rótulo não) e a niacina é pré-formada (o VDR é em NE).
DAILY_VALUES = {
    "energy_kcal": 2000,
    "carbohydrate_g": 300,
    "protein_g": 50,
    "lipids_g": 65,
    "cholesterol_mg": 300,
    "dietary_fiber_g": 25,
    "sodium_mg": 2000,
    "calcium_mg": 1000,
    "magnesium_mg": 420,
    "manganese_mg": 3,
    "phosphorus_mg": 700,
    "iron_mg": 14,
    "potassium_mg": 3500,
    "copper_mg": 0.9,
    "zinc_mg": 11,
    "rae_mcg": 800,
    "thiamine_mg": 1.2,
    "riboflavin_mg": 1.2,
    "pyridoxine_mg": 1.3,
    "niacin_mg": 15,
    "vitamin_c_mg": 100,
}

TEXT_FIELDS = {"id", "category", "description", "base_name", "preparation", "qualifiers"}
# Nutrientes comparados em /foods/{id}/substitutes, os de melhor cobertura na TACO.
SUBSTITUTE_FIELDS = ["energy_kcal", "protein_g", "lipids_g", "carbohydrate_g"]
VARIANT_FIELDS = ("id", "description", "preparation", "moisture_pct")

# Medidas caseiras da POF/IBGE. Tabela independente da TACO: os códigos de
# alimento são do IBGE e não correspondem aos `numero_alimento` da TACO.
MEASURE_COLUMNS = {
    "codigo_alimento": "pof_food_id",
    "descricao_alimento": "food_description",
    "codigo_preparacao": "preparation_code",
    "descricao_preparacao": "preparation",
    "codigo_medida": "measure_code",
    "descricao_medida": "measure",
    "codigo_medida_referencia": "reference_measure_code",
    "descricao_medida_referencia": "reference_measure",
    "quantidade_g": "grams",
    "codigo_fonte": "source_code",
    "descricao_fonte": "source_description",
}

# ---------------------------------------------------------------------------
# Carregamento dos dados
# ---------------------------------------------------------------------------


def _load_csv(filename: str, columns: dict[str, str]) -> pd.DataFrame:
    path = DATA_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(
            f"Arquivo de dados não encontrado: {path}. "
            "Execute 'python scripts/process_taco.py' para gerá-lo."
        )
    df = pd.read_csv(path)
    df = df.rename(columns=columns)
    for col in df.columns:
        if col not in TEXT_FIELDS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["id"] = df["id"].astype(int)
    return df


df_composition = _load_csv("taco_composicao.csv", COMPOSITION_COLUMNS)
df_fatty_acids = _load_csv("taco_acidos_graxos.csv", FATTY_ACIDS_COLUMNS)
df_amino_acids = _load_csv("taco_aminoacidos.csv", AMINO_ACIDS_COLUMNS)


def _load_measures() -> pd.DataFrame:
    path = POF_DIR / "pof_medidas_caseiras.csv"
    if not path.is_file():
        raise FileNotFoundError(
            f"Arquivo de dados não encontrado: {path}. "
            "Execute 'python scripts/process_pof.py' para gerá-lo."
        )
    return pd.read_csv(path).rename(columns=MEASURE_COLUMNS)


df_measures = _load_measures()


def _fold(texto: str) -> str:
    """Minúsculas sem acentos, para busca insensível a acentuação."""
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


# Descrições normalizadas (mesmo índice de df_composition), calculadas uma vez
# no import: "acucar" precisa encontrar "açúcar".
_searchable_descriptions = (
    df_composition["description"]
    .str.normalize("NFKD")
    .str.encode("ascii", "ignore")
    .str.decode("ascii")
    .str.lower()
)
_searchable_measure_foods = (
    df_measures["food_description"]
    .str.normalize("NFKD")
    .str.encode("ascii", "ignore")
    .str.decode("ascii")
    .str.lower()
)
_searchable_measures = (
    df_measures["measure"]
    .str.normalize("NFKD")
    .str.encode("ascii", "ignore")
    .str.decode("ascii")
    .str.lower()
)
_searchable_bases = (
    df_composition["base_name"]
    .str.normalize("NFKD")
    .str.encode("ascii", "ignore")
    .str.decode("ascii")
    .str.lower()
)

# ---------------------------------------------------------------------------
# Auxiliares
# ---------------------------------------------------------------------------


def _row_to_dict(row: pd.Series) -> dict:
    """Converte uma linha em dict seguro para JSON (NaN -> None, floats arredondados)."""
    result: dict = {}
    for key, value in row.to_dict().items():
        if isinstance(value, float):
            result[key] = None if math.isnan(value) else round(value, DECIMAL_PLACES)
        else:
            result[key] = value
    return result


def _get_food(food_id: int) -> dict:
    matches = df_composition[df_composition["id"] == food_id]
    if matches.empty:
        raise HTTPException(status_code=404, detail=f"Food with id {food_id} not found")
    return _row_to_dict(matches.iloc[0])


def _same_food(food: dict) -> pd.Series:
    """Máscara do mesmo alimento em qualquer preparo (`base_name` + `qualifiers`)."""
    return (df_composition["base_name"] == food["base_name"]) & (
        df_composition["qualifiers"].fillna("") == (food["qualifiers"] or "")
    )


def _daily_values_pct(valores: dict) -> dict[str, float | None]:
    """%VD (IN 75/2020) de cada nutriente com VDR; None quando não há dado."""
    return {
        campo: None if valores.get(campo) is None else round(valores[campo] / vdr * 100, 1)
        for campo, vdr in DAILY_VALUES.items()
    }


_DAILY_VALUES_QUERY = Query(
    description="Add daily_values_pct: % of the adult Daily Value (Anvisa IN 75/2020)",
)


def _nutrient_cols(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in TEXT_FIELDS]


def _find_row(df: pd.DataFrame, food_id: int) -> dict | None:
    """Linha do alimento como dict, ou None se a tabela não o contém."""
    matches = df[df["id"] == food_id]
    return None if matches.empty else _row_to_dict(matches.iloc[0])


# ---------------------------------------------------------------------------
# Modelos de resposta (só documentam o OpenAPI; não filtram as respostas)
# ---------------------------------------------------------------------------

_TIPOS_TEXTO = {
    "id": (int, ...),
    "category": (str, ...),
    "description": (str, ...),
    "base_name": (str, ...),
    "preparation": (str | None, None),
    "qualifiers": (str | None, None),
}


def _model_from_columns(name: str, columns: dict[str, str], *, texto: bool = True, **extra):
    campos = {
        campo: _TIPOS_TEXTO.get(campo, (float | None, None))
        for campo in columns.values()
        if texto or campo not in TEXT_FIELDS
    }
    return create_model(name, **campos, **extra)


CompositionOut = _model_from_columns("CompositionOut", COMPOSITION_COLUMNS)
FattyAcidsOut = _model_from_columns("FattyAcidsOut", FATTY_ACIDS_COLUMNS)
AminoAcidsOut = _model_from_columns("AminoAcidsOut", AMINO_ACIDS_COLUMNS)

_FoodFattyAcids = _model_from_columns("FoodFattyAcids", FATTY_ACIDS_COLUMNS, texto=False)
_FoodAminoAcids = _model_from_columns("FoodAminoAcids", AMINO_ACIDS_COLUMNS, texto=False)

FoodOut = create_model(
    "FoodOut",
    __base__=CompositionOut,
    fatty_acids=(_FoodFattyAcids | None, None),
    amino_acids=(_FoodAminoAcids | None, None),
)


# ---------------------------------------------------------------------------
# Modelos de requisição
# ---------------------------------------------------------------------------


class CompareRequest(BaseModel):
    ids: list[int] = Field(min_length=2, description="Food ids to compare")


class SumItem(BaseModel):
    id: int
    grams: float = Field(gt=0, description="Amount in grams")


class SumRequest(BaseModel):
    items: list[SumItem] = Field(min_length=1)


# ---------------------------------------------------------------------------
# Aplicação FastAPI
# ---------------------------------------------------------------------------

app = FastAPI(
    title="TACO Nutritional Data API",
    description=(
        "REST API for the Brazilian Table of Food Composition (TACO, 4th ed., "
        "NEPA/UNICAMP). All nutrient values refer to 100 g of edible portion."
    ),
    version=API_VERSION,
)


# Dados públicos e somente-leitura, sem credenciais: liberar qualquer origem é
# o que permite consumir a API de um front-end. É o mesmo cabeçalho que o
# GitHub Pages já devolve na versão estática.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "TACO Nutritional Data API",
        "version": API_VERSION,
        "description": "Brazilian Table of Food Composition (TACO)",
        "total_foods": len(df_composition),
        "docs": "/docs",
        "endpoints": [
            "GET  /health",
            "GET  /coverage",
            "GET  /consistency",
            "GET  /categories",
            "GET  /categories/{name}",
            "GET  /foods",
            "GET  /preparations",
            "GET  /measures",
            "GET  /measures/types",
            "GET  /foods/{id}",
            "GET  /foods/{id}/variants",
            "GET  /foods/{id}/substitutes",
            "GET  /foods/{id}/fatty-acids",
            "GET  /foods/{id}/amino-acids",
            "POST /foods/compare",
            "POST /foods/sum",
        ],
    }


@app.get("/coverage", tags=["meta"])
def coverage():
    """Quantos alimentos têm dado para cada nutriente.

    A TACO não mediu tudo para todos os alimentos: mais da metade da tabela não
    tem vitamina A nem colesterol, por exemplo. Saber disso antes de escolher a
    fonte de dados é mais útil do que descobrir com o campo vazio na resposta —
    é a mesma razão pela qual `/foods/sum` devolve `missing_values`.
    """
    total = len(df_composition)
    campos = [
        {
            "field": campo,
            "with_data": int(df_composition[campo].notna().sum()),
            "coverage_pct": round(df_composition[campo].notna().sum() / total * 100, 1),
        }
        for campo in _nutrient_cols(df_composition)
    ]
    return {
        "total_foods": total,
        # Pior cobertura primeiro: é o que decide se a TACO serve para o uso.
        "composition": sorted(campos, key=lambda c: c["coverage_pct"]),
        "tables": {
            "fatty_acids": {
                "foods": len(df_fatty_acids),
                "coverage_pct": round(len(df_fatty_acids) / total * 100, 1),
            },
            "amino_acids": {
                "foods": len(df_amino_acids),
                "coverage_pct": round(len(df_amino_acids) / total * 100, 1),
            },
        },
    }


# Composição centesimal: com o carboidrato calculado por diferença, as cinco
# frações somam 100 g. Fator kcal -> kJ declarado na metodologia da TACO.
_CENTESIMAL = ["moisture_pct", "protein_g", "lipids_g", "carbohydrate_g", "ash_g"]
KJ_PER_KCAL = 4.184


def _issues(mask: pd.Series, campos: list[str]) -> list[dict]:
    linhas = df_composition.loc[mask.fillna(False), ["id", "description", *campos]]
    return [_row_to_dict(row) for _, row in linhas.iterrows()]


@app.get("/consistency", tags=["meta"])
def consistency():
    """Alimentos em que a própria TACO contradiz a metodologia que publicou.

    Só verifica o que a metodologia permite verificar. A energia **não** é
    recalculada a partir dos macronutrientes: a TACO usou fatores de Atwater
    específicos por alimento, que não constam da tabela, e o fator genérico
    4/4/9 acusaria falsamente cerca de um terço dos alimentos. Os dados não são
    corrigidos — o relatório só aponta onde desconfiar.
    """
    d = df_composition
    soma = d[_CENTESIMAL].sum(axis=1, min_count=len(_CENTESIMAL))
    return {
        "checks": [
            {
                "check": "fiber_exceeds_carbohydrate",
                "description": "Dietary fiber above total carbohydrate, which includes fiber",
                "foods": _issues(
                    d["dietary_fiber_g"] > d["carbohydrate_g"],
                    ["dietary_fiber_g", "carbohydrate_g"],
                ),
            },
            {
                "check": "energy_kj_mismatch",
                "description": f"energy_kj differs from energy_kcal x {KJ_PER_KCAL} by over 1 kJ",
                "foods": _issues(
                    (d["energy_kj"] - d["energy_kcal"] * KJ_PER_KCAL).abs() > 1,
                    ["energy_kcal", "energy_kj"],
                ),
            },
            {
                # Carboidrato zero é convenção da TACO para carnes e peixes (a
                # diferença daria negativo ou foi desprezada), não erro: fica de fora.
                "check": "proximates_not_100g",
                "description": "Proximates (with carbohydrate by difference) off 100 g by over 1 g",
                "foods": _issues((d["carbohydrate_g"] > 0) & ((soma - 100).abs() > 1), _CENTESIMAL),
            },
        ],
    }


@app.get("/health", tags=["meta"])
def health():
    return {
        "status": "ok",
        "total_foods": len(df_composition),
        "total_measures": len(df_measures),
    }


# -- Categorias --------------------------------------------------------------


@app.get("/categories", tags=["categories"])
def list_categories():
    counts = (
        df_composition.groupby("category")
        .size()
        .reset_index(name="food_count")
        .sort_values("category")
    )
    return counts.to_dict(orient="records")


@app.get("/categories/{name}", tags=["categories"])
def get_category(name: str):
    matches = df_composition[df_composition["category"].str.lower() == name.lower()]
    if matches.empty:
        raise HTTPException(status_code=404, detail=f"Category '{name}' not found")
    foods = matches[["id", "description"]].to_dict(orient="records")
    return {
        "category": matches.iloc[0]["category"],
        "food_count": len(foods),
        "foods": foods,
    }


@app.get("/preparations", tags=["categories"])
def list_preparations():
    """Formas de preparo reconhecidas e quantos alimentos há em cada uma."""
    counts = df_composition.groupby("preparation").size().reset_index(name="food_count")
    return counts.sort_values("preparation").to_dict(orient="records")


# -- Medidas caseiras (POF/IBGE) ----------------------------------------------


@app.get("/measures", tags=["measures"])
def list_measures(
    search: str | None = Query(None, description="Search term for the POF food description"),
    measure: str | None = Query(None, description="Exact measure name, e.g. 'colher de sopa'"),
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(25, ge=1, le=100, description="Max items to return"),
):
    """Peso em gramas de medidas caseiras, da Tabela de Medidas Referidas (POF/IBGE).

    Tabela independente da TACO: `pof_food_id` é o código do alimento no IBGE e
    **não** corresponde ao `id` da TACO. Não há equivalência automática entre as
    duas — veja a nota em `docs/dicionario-dados.md`.
    """
    filtered = df_measures
    if search:
        filtered = filtered[
            _searchable_measure_foods.str.contains(_fold(search), na=False, regex=False)
        ]
    if measure:
        filtered = filtered[_searchable_measures.loc[filtered.index] == _fold(measure)]

    total = len(filtered)
    page = filtered.iloc[skip : skip + limit]
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "measures": [_row_to_dict(row) for _, row in page.iterrows()],
    }


@app.get("/measures/types", tags=["measures"])
def list_measure_types():
    """Tipos de medida caseira e em quantos registros cada um aparece."""
    counts = df_measures["measure"].value_counts().reset_index()
    counts.columns = ["measure", "record_count"]
    return counts.sort_values("measure").to_dict(orient="records")


# -- Alimentos ----------------------------------------------------------------


@app.get("/foods", tags=["foods"])
def list_foods(
    search: str | None = Query(None, description="Search term for food description"),
    base_name: str | None = Query(None, description="Exact base food name, e.g. 'arroz'"),
    preparation: str | None = Query(
        None,
        description="Preparation: cru, cozido, frito, grelhado, assado, refogado, torrado",
    ),
    sort: str | None = Query(
        None,
        description="Nutrient field to sort by, e.g. 'iron_mg'; prefix '-' for descending",
    ),
    min_value: float | None = Query(None, description="Minimum value of the sort nutrient"),
    max_value: float | None = Query(None, description="Maximum value of the sort nutrient"),
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(25, ge=1, le=100, description="Max items to return"),
):
    """Lista, busca e ranqueia alimentos.

    Com `sort`, cada item traz também o valor do nutriente ordenado (por 100 g).
    Alimentos sem dado para esse nutriente vão para o fim, em qualquer direção;
    `min_value`/`max_value` os excluem, pois não há valor a comparar.
    """
    campo = sort.removeprefix("-") if sort else None
    if campo is not None and campo not in _nutrient_cols(df_composition):
        raise HTTPException(
            status_code=422,
            detail=f"Invalid sort field '{campo}'. Valid: {_nutrient_cols(df_composition)}",
        )
    if campo is None and (min_value is not None or max_value is not None):
        raise HTTPException(status_code=422, detail="min_value/max_value require sort")

    filtered = df_composition
    if search:
        filtered = filtered[
            _searchable_descriptions.str.contains(_fold(search), na=False, regex=False)
        ]
    if base_name:
        filtered = filtered[_searchable_bases.loc[filtered.index] == _fold(base_name)]
    if preparation:
        filtered = filtered[filtered["preparation"] == _fold(preparation)]

    colunas = ["id", "category", "description"]
    if campo:
        if min_value is not None:
            filtered = filtered[filtered[campo] >= min_value]
        if max_value is not None:
            filtered = filtered[filtered[campo] <= max_value]
        # Ordenação estável: empates mantêm a ordem da TACO (por id).
        filtered = filtered.sort_values(
            campo, ascending=not sort.startswith("-"), kind="stable", na_position="last"
        )
        colunas.append(campo)

    total = len(filtered)
    page = filtered.iloc[skip : skip + limit][colunas]
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        # _row_to_dict: NaN -> None e o arredondamento que preserva o traço.
        "foods": [_row_to_dict(row) for _, row in page.iterrows()],
    }


@app.get("/foods/{food_id}", tags=["foods"], responses={200: {"model": FoodOut}})
def get_food(food_id: int, daily_values: Annotated[bool, _DAILY_VALUES_QUERY] = False):
    """Composição completa por 100 g; com `daily_values`, também o %VD por 100 g."""
    food = _get_food(food_id)
    if daily_values:
        food["daily_values_pct"] = _daily_values_pct(food)

    for chave, df in (("fatty_acids", df_fatty_acids), ("amino_acids", df_amino_acids)):
        row = _find_row(df, food_id)
        if row is not None:
            food[chave] = {k: v for k, v in row.items() if k not in TEXT_FIELDS}

    return food


@app.get("/foods/{food_id}/variants", tags=["foods"])
def get_food_variants(food_id: int):
    """O mesmo alimento nas outras formas de preparo disponíveis na TACO.

    Agrupa por `base_name` + `qualifiers` — "Arroz, tipo 1, cru" e "Arroz,
    tipo 1, cozido" são variantes; "Arroz, integral, cru" não é.

    Os valores continuam sendo por 100 g do alimento **como está**: cozinhar
    incorpora água, então comparar 100 g de cru com 100 g de cozido mede
    sobretudo a diferença de umidade, e não a retenção do nutriente. Por isso
    `moisture_pct` acompanha cada variante, e a API não calcula retenção: a
    TACO amostra cru e cozido de forma independente, sem fator de rendimento.
    """
    food = _get_food(food_id)
    irmaos = df_composition[_same_food(food) & (df_composition["id"] != food_id)]
    return {
        "id": food_id,
        "base_name": food["base_name"],
        "qualifiers": food["qualifiers"],
        "preparation": food["preparation"],
        "moisture_pct": food["moisture_pct"],
        # _row_to_dict mantém o arredondamento e o NaN -> None do resto da API.
        "variants": [
            {k: v for k, v in _row_to_dict(row).items() if k in VARIANT_FIELDS}
            for _, row in irmaos.iterrows()
        ],
    }


@app.get("/foods/{food_id}/substitutes", tags=["foods"])
def get_food_substitutes(
    food_id: int,
    limit: Annotated[int, Query(ge=1, le=50, description="Max items to return")] = 5,
):
    """Alimentos da mesma categoria com macronutrientes mais parecidos, por 100 g.

    `distance` é a distância euclidiana entre os `compared_fields`, cada um em %
    do Valor Diário: 0 é composição igual. Só entram na conta os campos que o
    alimento tem, e só concorre quem tem todos eles; com menos de dois campos, a
    lista sai vazia. Outros preparos do mesmo alimento ficam em `/variants`.

    A semelhança é só nutricional: não considera sabor, uso culinário, preparo,
    alergia nem dieta clínica.
    """
    food = _get_food(food_id)
    campos = [c for c in SUBSTITUTE_FIELDS if food[c] is not None]
    substitutos = []
    if len(campos) >= 2:
        candidatos = df_composition[
            (df_composition["category"] == food["category"]) & ~_same_food(food)
        ]
        diferencas = candidatos[campos].sub([food[c] for c in campos])
        pct_vd = diferencas.div([DAILY_VALUES[c] for c in campos]) * 100
        distancias = (pct_vd**2).sum(axis=1, skipna=False) ** 0.5
        for indice, distancia in distancias.dropna().nsmallest(limit).items():
            linha = _row_to_dict(df_composition.loc[indice])
            substitutos.append(
                {k: linha[k] for k in ("id", "description", *SUBSTITUTE_FIELDS)}
                | {"distance": round(distancia, 1)}
            )
    return {
        "id": food_id,
        "description": food["description"],
        "category": food["category"],
        **{c: food[c] for c in SUBSTITUTE_FIELDS},
        "compared_fields": campos,
        "substitutes": substitutos,
    }


@app.get("/foods/{food_id}/fatty-acids", tags=["foods"], responses={200: {"model": FattyAcidsOut}})
def get_food_fatty_acids(food_id: int):
    _get_food(food_id)  # 404 se o alimento não existe
    row = _find_row(df_fatty_acids, food_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"No fatty acid data for food id {food_id}")
    return row


@app.get("/foods/{food_id}/amino-acids", tags=["foods"], responses={200: {"model": AminoAcidsOut}})
def get_food_amino_acids(food_id: int):
    _get_food(food_id)
    row = _find_row(df_amino_acids, food_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"No amino acid data for food id {food_id}")
    return row


# -- Comparação e soma ---------------------------------------------------------


@app.post("/foods/compare", tags=["tools"], responses={200: {"model": list[CompositionOut]}})
def compare_foods(body: CompareRequest):
    return [_get_food(fid) for fid in body.ids]


@app.post("/foods/sum", tags=["tools"])
def sum_nutrients(body: SumRequest, daily_values: Annotated[bool, _DAILY_VALUES_QUERY] = False):
    """Soma os nutrientes de uma lista de alimentos ponderada pela quantidade em gramas.

    Os valores da TACO referem-se a 100 g de parte comestível; cada alimento
    contribui proporcionalmente a ``grams / 100``.

    Nutriente sem dado na TACO não entra na soma. ``missing_values`` informa,
    por nutriente, quantos itens não tinham valor — sem isso o total pareceria
    exato quando na verdade é parcial.
    """
    nutrient_keys = _nutrient_cols(df_composition)
    totals: dict[str, float] = {k: 0.0 for k in nutrient_keys}
    missing: dict[str, int] = {}
    foods_used: list[dict] = []

    for item in body.items:
        food = _get_food(item.id)
        factor = item.grams / 100.0
        foods_used.append({"id": item.id, "description": food["description"], "grams": item.grams})
        for key in nutrient_keys:
            val = food.get(key)
            if val is None:
                missing[key] = missing.get(key, 0) + 1
            else:
                totals[key] += val * factor

    totals = {k: round(v, DECIMAL_PLACES) for k, v in totals.items()}
    resposta = {"items": foods_used, "total_nutrients": totals, "missing_values": missing}
    if daily_values:
        # Total parcial quando há missing_values: o %VD herda essa ressalva.
        resposta["daily_values_pct"] = _daily_values_pct(totals)
    return resposta
