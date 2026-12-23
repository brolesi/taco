# Dicionário de Dados — CSVs processados

Os arquivos em [`data/processed/taco/`](../data/processed/taco/) são gerados por
[`scripts/process_taco.py`](../scripts/process_taco.py) a partir da planilha original
`data/raw/taco/Taco_4a_edicao_2011.xls` (TACO, 4ª edição, NEPA/UNICAMP).

Todos os valores nutricionais referem-se a **100 g de parte comestível** do alimento.

A versão legível por máquina deste dicionário é o
[`datapackage.json`](../datapackage.json) (Frictionless Data), com tipos,
unidades, chaves primárias e restrições de cada coluna. Ele exige valor ≥ 0 em
todos os nutrientes, **exceto** `carboidrato_g`: calculado por diferença, ele
tem quatro médias levemente negativas na planilha original (corimba crua,
tucunaré cru, capa de contra-filé grelhada e fígado de frango cru, de −0,007 a
−0,045 g), mantidas como estão.

## Valores especiais

| Valor no CSV | Origem na planilha | Significado |
|---|---|---|
| `1e-05` | `Tr` | Traço: quantidade abaixo do limite de quantificação |
| vazio (NaN) | vazio ou `NA` | Não analisado / não aplicável |

A coluna `categoria` é derivada das **linhas separadoras** presentes nas abas da
planilha original (os alimentos não estão numerados em faixas contíguas por
categoria). Na aba de aminoácidos, que não possui separadores, a categoria é
obtida pelo `numero_alimento` a partir da aba de composição. As 15 categorias,
com os rótulos exatos da publicação:

| Categoria | Alimentos (composição) |
|---|---|
| Alimentos preparados | 32 |
| Bebidas (alcoólicas e não alcoólicas) | 14 |
| Carnes e derivados | 123 |
| Cereais e derivados | 63 |
| Frutas e derivados | 96 |
| Gorduras e óleos | 14 |
| Leguminosas e derivados | 30 |
| Leite e derivados | 24 |
| Miscelâneas | 9 |
| Nozes e sementes | 11 |
| Outros alimentos industrializados | 5 |
| Ovos e derivados | 7 |
| Pescados e frutos do mar | 50 |
| Produtos açucarados | 20 |
| Verduras, hortaliças e derivados | 99 |

## Facetas da descrição

As descrições da TACO são facetadas por vírgula ("Arroz, integral, cozido"). O
pipeline separa o primeiro termo como `base`, reconhece uma forma de preparo
entre os demais (canonizada: "crua" e "cru" viram `cru`) e preserva o restante
em `qualificadores`. Apenas `taco_composicao.csv` recebe essas colunas — as
outras abas repetem as mesmas descrições.

Os sete preparos reconhecidos e sua cobertura: `cru` (228), `cozido` (57),
`frito` (25), `grelhado` (22), `assado` (19), `refogado` (8), `torrado` (5).
Os 233 alimentos restantes não declaram preparo na descrição e ficam com
`preparo` vazio.

## `taco_composicao.csv` (597 alimentos)

Composição centesimal, minerais e vitaminas. A coluna "Campo na API" indica o nome
exposto pela API REST.

| Coluna | Unidade | Descrição | Campo na API |
|---|---|---|---|
| `numero_alimento` | — | Identificador do alimento na TACO | `id` |
| `descricao` | — | Descrição do alimento | `description` |
| `categoria` | — | Categoria do alimento | `category` |
| `base` | — | Alimento-base (1º termo da descrição) | `base_name` |
| `preparo` | — | Forma de preparo canônica, se houver | `preparation` |
| `qualificadores` | — | Demais termos da descrição, na ordem original | `qualifiers` |
| `umidade_pct` | % | Umidade | `moisture_pct` |
| `energia_kcal` | kcal | Energia | `energy_kcal` |
| `energia_kj` | kJ | Energia | `energy_kj` |
| `proteina_g` | g | Proteína | `protein_g` |
| `lipideos_g` | g | Lipídeos totais | `lipids_g` |
| `colesterol_mg` | mg | Colesterol | `cholesterol_mg` |
| `carboidrato_g` | g | Carboidrato total | `carbohydrate_g` |
| `fibra_g` | g | Fibra alimentar | `dietary_fiber_g` |
| `cinzas_g` | g | Cinzas (resíduo mineral) | `ash_g` |
| `calcio_mg` | mg | Cálcio | `calcium_mg` |
| `magnesio_mg` | mg | Magnésio | `magnesium_mg` |
| `manganes_mg` | mg | Manganês | `manganese_mg` |
| `fosforo_mg` | mg | Fósforo | `phosphorus_mg` |
| `ferro_mg` | mg | Ferro | `iron_mg` |
| `sodio_mg` | mg | Sódio | `sodium_mg` |
| `potassio_mg` | mg | Potássio | `potassium_mg` |
| `cobre_mg` | mg | Cobre | `copper_mg` |
| `zinco_mg` | mg | Zinco | `zinc_mg` |
| `retinol_mcg` | µg | Retinol | `retinol_mcg` |
| `RE_mcg` | µg | Equivalente de retinol (RE) | `re_mcg` |
| `RAE_mcg` | µg | Equivalente de atividade de retinol (RAE) | `rae_mcg` |
| `tiamina_mg` | mg | Tiamina (vitamina B1) | `thiamine_mg` |
| `riboflavina_mg` | mg | Riboflavina (vitamina B2) | `riboflavin_mg` |
| `piridoxina_mg` | mg | Piridoxina (vitamina B6) | `pyridoxine_mg` |
| `niacina_mg` | mg | Niacina (vitamina B3) | `niacin_mg` |
| `vitamina_c_mg` | mg | Vitamina C | `vitamin_c_mg` |

## `taco_acidos_graxos.csv` (423 alimentos)

Perfil de ácidos graxos. Notação `cX_Y`: cadeia com X carbonos e Y insaturações.

| Coluna | Unidade | Descrição | Campo na API |
|---|---|---|---|
| `numero_alimento` | — | Identificador do alimento | `id` |
| `descricao` | — | Descrição do alimento | `description` |
| `categoria` | — | Categoria do alimento | `category` |
| `saturados_g` | g | Ácidos graxos saturados totais | `saturated_g` |
| `monoinsaturados_g` | g | Monoinsaturados totais | `monounsaturated_g` |
| `poliinsaturados_g` | g | Poli-insaturados totais | `polyunsaturated_g` |
| `c12_0_g` | g | Láurico (12:0) | `c12_0_g` |
| `c14_0_g` | g | Mirístico (14:0) | `c14_0_g` |
| `c16_0_g` | g | Palmítico (16:0) | `c16_0_g` |
| `c18_0_g` | g | Esteárico (18:0) | `c18_0_g` |
| `c20_0_g` | g | Araquídico (20:0) | `c20_0_g` |
| `c22_0_g` | g | Beênico (22:0) | `c22_0_g` |
| `c24_0_g` | g | Lignocérico (24:0) | `c24_0_g` |
| `c14_1_g` | g | Miristoleico (14:1) | `c14_1_g` |
| `c16_1_g` | g | Palmitoleico (16:1) | `c16_1_g` |
| `c18_1_g` | g | Oleico (18:1) | `c18_1_g` |
| `c20_1_g` | g | Gadoleico (20:1) | `c20_1_g` |
| `c18_2n6_g` | g | Linoleico (18:2 n-6) | `c18_2_n6_g` |
| `c18_3n3_g` | g | Alfa-linolênico (18:3 n-3) | `c18_3_n3_g` |
| `c20_4_g` | g | Araquidônico (20:4) | `c20_4_g` |
| `c20_5_g` | g | EPA (20:5) | `epa_c20_5_g` |
| `c22_5_g` | g | DPA (22:5) | `dpa_c22_5_g` |
| `c22_6_g` | g | DHA (22:6) | `dha_c22_6_g` |
| `c18_1t_g` | g | Trans-oleico (18:1t) | `trans_c18_1_g` |
| `c18_2t_g` | g | Trans-linoleico (18:2t) | `trans_c18_2_g` |

## `taco_aminoacidos.csv` (26 alimentos)

Perfil de aminoácidos, disponível apenas para um subconjunto de alimentos.

| Coluna | Unidade | Descrição | Campo na API |
|---|---|---|---|
| `numero_alimento` | — | Identificador do alimento | `id` |
| `descricao` | — | Descrição do alimento | `description` |
| `categoria` | — | Categoria do alimento | `category` |
| `triptofano_g` | g | Triptofano | `tryptophan_g` |
| `treonina_g` | g | Treonina | `threonine_g` |
| `isoleucina_g` | g | Isoleucina | `isoleucine_g` |
| `leucina_g` | g | Leucina | `leucine_g` |
| `lisina_g` | g | Lisina | `lysine_g` |
| `metionina_g` | g | Metionina | `methionine_g` |
| `cistina_g` | g | Cistina | `cystine_g` |
| `fenilalanina_g` | g | Fenilalanina | `phenylalanine_g` |
| `tirosina_g` | g | Tirosina | `tyrosine_g` |
| `valina_g` | g | Valina | `valine_g` |
| `arginina_g` | g | Arginina | `arginine_g` |
| `histidina_g` | g | Histidina | `histidine_g` |
| `alanina_g` | g | Alanina | `alanine_g` |
| `acido_aspartico_g` | g | Ácido aspártico | `aspartic_acid_g` |
| `acido_glutamico_g` | g | Ácido glutâmico | `glutamic_acid_g` |
| `glicina_g` | g | Glicina | `glycine_g` |
| `prolina_g` | g | Prolina | `proline_g` |
| `serina_g` | g | Serina | `serine_g` |

## Valores diários (%VD)

`GET /foods/{id}?daily_values=true` e `POST /foods/sum?daily_values=true`
acrescentam `daily_values_pct`: quanto o alimento (por 100 g) ou a soma
representa do Valor Diário de Referência para adultos do **Anexo II da
IN 75/2020 da Anvisa**, com uma casa decimal.

| Campo da API | VDR | Campo da API | VDR |
|---|---|---|---|
| `energy_kcal` | 2.000 kcal | `phosphorus_mg` | 700 mg |
| `carbohydrate_g` | 300 g | `iron_mg` | 14 mg |
| `protein_g` | 50 g | `potassium_mg` | 3.500 mg |
| `lipids_g` | 65 g | `copper_mg` | 900 µg (0,9 mg) |
| `cholesterol_mg` | 300 mg | `zinc_mg` | 11 mg |
| `dietary_fiber_g` | 25 g | `rae_mcg` (vitamina A) | 800 µg RAE |
| `sodium_mg` | 2.000 mg | `thiamine_mg` | 1,2 mg |
| `calcium_mg` | 1.000 mg | `riboflavin_mg` | 1,2 mg |
| `magnesium_mg` | 420 mg | `pyridoxine_mg` (B6) | 1,3 mg |
| `manganese_mg` | 3 mg | `niacin_mg` | 15 mg NE |
| | | `vitamin_c_mg` | 100 mg |

Não é o %VD de um rótulo, e há três diferenças a conhecer:

- **Carboidrato**: na TACO ele inclui a fibra alimentar (é calculado por
  diferença); no rótulo, a fibra é declarada à parte, com fator de energia
  próprio. O %VD de `carbohydrate_g` fica, portanto, acima do de um rótulo.
- **Niacina**: o VDR é em equivalentes de niacina (NE, que somam a niacina
  formada a partir do triptofano); a TACO traz a niacina pré-formada, então o
  %VD fica subestimado.
- **Ácidos graxos** (saturados, trans etc.) têm VDR, mas estão na tabela de
  ácidos graxos, não na composição, e ficam de fora.

Nutriente sem dado sai `null`, nunca 0%. O traço (`1e-05`) vira `0.0`. Na
soma, o %VD herda a ressalva de `missing_values`: é sobre um total parcial.

## Substitutos por proximidade nutricional

`GET /foods/{id}/substitutes` devolve os alimentos da **mesma categoria** mais
próximos em `energy_kcal`, `protein_g`, `lipids_g` e `carbohydrate_g`, por
100 g. `distance` é a distância euclidiana com cada diferença expressa em % do
Valor Diário (tabela acima): 0 é composição igual.

- **É semelhança nutricional, não recomendação**: não considera sabor, uso
  culinário, alergia nem dieta clínica, e pode sugerir um alimento cru para um
  cozido. Vitaminas, minerais e fibra também não entram na conta.
- **Categoria**: sem esse limite, a conta aproximaria feijão cozido de shoyu e
  batata de laranja. O custo é perder trocas entre categorias (arroz por
  mandioca, por exemplo).
- **Dado ausente**: `compared_fields` informa o que foi comparado. Óleos e
  azeites não têm proteína nem carboidrato na TACO e são comparados só por
  energia e lipídeos. Com menos de dois campos (leite integral, sal), a lista
  sai vazia.
- Outros preparos do mesmo alimento ficam em `/foods/{id}/variants`.

## Dado aberto interligado (RDF)

<https://brolesi.github.io/taco/taco.ttl> traz as três tabelas da TACO em
Turtle, geradas por [`scripts/build_rdf.py`](../scripts/build_rdf.py) a cada
publicação do site. Os identificadores usam `#` e resolvem para o próprio
arquivo:

| URI (`https://brolesi.github.io/taco/taco.ttl#…`) | O que é |
|---|---|
| `alimento-561` | Alimento, pelo `numero_alimento` |
| `categoria-cereais-e-derivados` | Categoria (`skos:Concept`) |
| `ferro_mg` | Propriedade com o mesmo nome da coluna do CSV |

Cada nutriente traz a unidade (`qudt:hasUnit`, sempre por 100 g), o tagname
INFOODS (`skos:notation`) e a substância no ChEBI (`dcterms:subject`). Os dois
mapeamentos são mantidos no `datapackage.json`, nas chaves `infoods` e
`rdfType`. Os valores têm 5 casas decimais, como na API: traço é `0.00001`, e
nutriente não analisado não tem tripla.

Ficam sem ligação, em vez de forçar uma aproximada:

- **ChEBI**: energia, fibra e cinzas (não são uma substância) e os ácidos
  graxos trans (a coluna não identifica o isômero).
- **INFOODS**: `RE_mcg` e `c18_2t_g`, sem tagname confirmado na fonte
  consultada (tabela de nutrientes da USDA).
- **Alimentos**: apenas a classe `Alimento` é ligada à FoodOn (*food product*).
  Ligar cada um dos 597 exigiria curadoria manual, pelo mesmo motivo da POF
  (abaixo): nome parecido não garante mesma variedade e preparo.

## Cobertura dos dados

A TACO não analisou todos os nutrientes em todos os alimentos. Saber o que
falta **antes** de escolher a fonte evita descobrir com o campo vazio no meio
de uma análise. Números da versão atual (`GET /coverage` devolve isso ao vivo):

| Nutriente | Alimentos com dado | Cobertura |
|---|---|---|
| `RAE_mcg` / `RE_mcg` (vitamina A) | 255 | 42,7% |
| `colesterol_mg` | 266 | 44,6% |
| `retinol_mcg` | 273 | 45,7% |
| `fibra_g` | 362 | 60,6% |
| `vitamina_c_mg` | 369 | 61,8% |
| `niacina_mg` | 565 | 94,6% |
| `energia_kcal`, `energia_kj` | 591 | 99,0% |

As tabelas complementares cobrem menos ainda: ácidos graxos existem para 423
alimentos (70,9%) e aminoácidos para apenas 26 (4,4%).

Um valor ausente (NaN) significa "não analisado", e é diferente de `Tr`
(traço, gravado como `1e-05`) e de zero. Por isso `/foods/sum` devolve
`missing_values` em vez de somar ausência como zero.

No ranking (`GET /foods?sort=`), alimentos sem dado para o nutriente ordenado
vão para o fim da lista em qualquer direção, e `min_value`/`max_value` os
excluem — ausência não é tratada como zero em nenhum dos dois casos.

## Consistência dos dados

A planilha da TACO contradiz, em poucos alimentos, a metodologia que a própria
publicação descreve. Os CSVs mantêm os valores originais; `GET /consistency`
lista os casos para que o consumidor saiba onde desconfiar:

| Verificação | Regra da metodologia | Alimentos |
|---|---|---|
| `fiber_exceeds_carbohydrate` | O carboidrato (por diferença) inclui a fibra alimentar | 7 — alface crespa, cebolinha, jurubeba, abacate, pequi, caldo de galinha em tablete, tremoço |
| `energy_kj_mismatch` | 1 kcal = 4,184 kJ (tolerância de 1 kJ) | 2 — corvina do mar crua, ervilha em vagem |
| `proximates_not_100g` | Umidade + proteína + lipídeos + carboidrato + cinzas = 100 g (tolerância de 1 g) | 1 — cerveja pilsen, cujo teor alcoólico não está na planilha |

A verificação de 100 g ignora alimentos com carboidrato zero: em carnes e
peixes a TACO registra zero em vez da diferença (que daria negativa ou
desprezível), e 44 deles se afastam de 100 g por até 3,4 g por esse motivo.

A energia **não** é recalculada a partir dos macronutrientes. A TACO usou
fatores de Atwater específicos por alimento, que não constam da tabela, e
álcool a 6,93 kcal/g; com os fatores genéricos 4/4/9, cerca de 167 alimentos
pareceriam errados sem estar.

## `pof_medidas_caseiras.csv` (11.801 registros)

Gerado por [`scripts/process_pof.py`](../scripts/process_pof.py) a partir de
`data/raw/pof/tabelamedidas_bd.xls` (Tabela de Medidas Referidas para os
Alimentos Consumidos no Brasil, POF 2008-2009, IBGE). Informa **quanto pesa em
gramas** cada medida caseira de um alimento: 1.119 alimentos e 103 tipos de
medida ("colher de sopa", "concha", "fatia", "unidade").

| Coluna | Unidade | Descrição | Campo na API |
|---|---|---|---|
| `codigo_alimento` | — | Código do alimento no IBGE | `pof_food_id` |
| `descricao_alimento` | — | Descrição do alimento na POF | `food_description` |
| `codigo_preparacao` | — | Código da preparação | `preparation_code` |
| `descricao_preparacao` | — | Preparação (`NAO SE APLICA` quando não há) | `preparation` |
| `codigo_medida` | — | Código do tipo de medida | `measure_code` |
| `descricao_medida` | — | Tipo de medida caseira | `measure` |
| `codigo_medida_referencia` | — | Código da medida de referência | `reference_measure_code` |
| `descricao_medida_referencia` | — | Medida usada como referência | `reference_measure` |
| `quantidade_g` | g | Peso da medida | `grams` |
| `codigo_fonte` | — | Código da fonte bibliográfica (ver publicação da POF) | `source_code` |
| `descricao_fonte` | — | Descrição do alimento na fonte | `source_description` |

### Não há equivalência automática entre POF e TACO

`codigo_alimento` (IBGE) e `numero_alimento` (TACO) são numerações
independentes, e **este repositório não faz a ponte entre elas**. Medimos o
quanto uma correspondência automática cobriria: apenas 147 dos 1.119 alimentos
da POF (13%) têm nome-base idêntico a algum alimento da TACO, e desses só 82
são inequívocos — "arroz" na POF corresponde a 6 alimentos da TACO, "feijão" a
15, que diferem em variedade e preparo e, portanto, em composição.

Por isso `/foods/sum` continua exigindo gramas: converter medida em gramas
automaticamente exigiria escolher por conta própria *qual* arroz, e um erro
nessa escolha vira erro de nutriente sem que o consumidor perceba. O caminho
correto é consultar `/measures` para descobrir o peso e passar as gramas.
