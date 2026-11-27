# Etapa 5 — Remoção de elementos gráficos e preservação dos traçados

**Projeto:** Introdução ao Processamento Digital de Imagens, UFPB, 2026.2.
**Professor:** Leonardo. **Sessão:** 26/11/2026.
**Entrega desta etapa:** representação RGB limpa de Normal, Still e VSD, máscaras,
coordenadas, régua temporal original, diagnóstico reproduzível e validação.

## 1. Escopo, materiais e referência inicial

A especificação oficial, p. 1, §2, Requisito 2, item 2, exige eliminar a grade
e remover eixos, escalas, anotações e rótulos automaticamente. O projeto
rastreia essas obrigações como R06–R07. Os intermediários atendem à parcela de
R15 correspondente a esta etapa. A Etapa 4 fornece, para cada painel, um
`GraphROI` RGB de 8 bits e sua origem na figura. A correlação da Etapa 2
continua disponível para os filtros espaciais previstos em R08.

Foram consultados o AGENTS.md, os quatro relatórios anteriores, os planos de
implementação e de validação, os requisitos, o código de correlação e
segmentação e os recortes e metadados da Etapa 4. A autorização explícita
para esta sessão estende o escopo à Etapa 5. As decisões de limiares,
conectividade, política de contato e critérios de validação são escolhas
técnicas do grupo para o anexo oficial.

| Fonte local | Uso nesta etapa |
|---|---|
| `docs/references/Especificacao_do_Trabalho_Pratico.pdf`, páginas físicas 1–2 | Exigências de automação e intermediários, sequência de operações e entregáveis. |
| `docs/references/PDI2026.2.pdf`, pp. 100–101 e 114–122 | Vetor RGB, diagonal acromática, matiz, saturação e brilho em HSV. |
| Mesmo conjunto de slides, pp. 179 e 185 | Limiarização como operação pontual e máscara binária. |
| Mesmo conjunto, pp. 191–199 e 218 | Operadores de vizinhança, extensão de borda e contraste entre médias e derivadas. A passagem de adjacência fundamenta a discussão de caminhos digitais, e a escolha de oito vizinhos foi verificada nesta etapa. |
| `data/raw/Figure1.png` e `outputs/intermediate/segmentation/` | PNG oficial 707 × 867 em RGB, respectivas ROIs e coordenadas da etapa anterior. |

SHA-256 conferido antes e depois, além de ser verificado pelo executor e pelos
testes do anexo: `46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b`.

A sessão começou com 74 commits e `main` sincronizada com `origin/main` no
commit `d4b22e279f94511c687bc9a5cf69713abae8dc80`. O GitHub confirmou
`PRIVATE`. O ambiente existente usou Python 3.11.0, NumPy 2.2.6,
OpenCV 4.12.0, Pillow 12.0.0 e Pytest 8.4.2. A referência inicial foi de
78 aprovados, zero falhas e zero skips, em 2,74 s no modo detalhado e
1,28 s no resumido.

## 2. Fundamentos matemáticos

### Cor, intensidade e máscaras

Os valores RGB pertencem a `[0,255]`. Se `V=max(R,G,B)` e
`C=V-min(R,G,B)`, a diagonal `R=G=B` tem `C=0`. Em HSV normalizado,
o valor é `V/255` e a saturação é `S=C/V` para `V>0`, com `S=0` para
preto. Por exemplo, se B é máximo e `C>0`, o matiz em graus é
`H=60(4+(R-G)/C)`. A comparação experimental usa HSV de 8 bits do OpenCV,
com matiz entre 0 e 179, e saturação e valor entre 0 e 255.

O excesso de azul é `e=B-max(R,G)`. Por exemplo, (194,194,197) fornece
`e=3` e (230,230,230) fornece `e=0`. Um texto em (35,41,191)
e uma curva na mesma cor dão `e=150`. A distinção precisa da posição e da
estrutura dos pixels. A subtração usa `int16` para preservar resultados
negativos. A intensidade média `(R+G+B)/3` foi comparada experimentalmente.

A máscara de frente `F` marca tudo cujo menor canal é inferior a 255.
A máscara azul `B_c` marca `e>=2`. A máscara neutra `N` corresponde a
`F ∩ {C<=8} ∩ complemento(B_c)`. A interseção é um E lógico, a união é
um OU, e o complemento inverte verdadeiro/falso. A grade e o quadro só
recebem pixels neutros. Isso protege a informação cromática quando uma
curva cruza as linhas. Se a rasterização deixa uma interseção indistinguível
de cinza, a identidade do pixel é indeterminada.

### Projeções e detecção de linhas

Uma projeção horizontal conta `p(y)=Σ_x N(y,x)`; a vertical conta
`p(x)=Σ_y N(y,x)`. Para identificar grade, a proporção para uma
linha de comprimento L é `p/max(1,L-b)`, onde b é o número de pixels
azuis observados. Exige-se também pelo menos `0,12 L` pixels neutros.
Exemplo com L=10, cinco azuis, quatro neutros e um branco. Quatro neutros
sobre dez dão 40%. Quatro entre os cinco pixels que não são azuis dão
80% de suporte. O limite absoluto impede declarar grade quando sobram
poucas observações. As faixas detectadas indicam onde procurar pixels
neutros, conservando o azul e o branco nessas posições.

### Conectividade, geometria e continuidade

Um componente conexo é um conjunto maximal em que cada par de pixels está
ligado por um caminho do mesmo objeto. Quatro vizinhos usam
`|dx|+|dy|=1`. Oito usam `max(|dx|,|dy|)=1`. Por exemplo, (0,0) e
(1,1) formam um componente com oito vizinhos e dois com quatro.
A rotulagem produz identificador, caixa, largura, altura e área em pixels.
A proporção largura/altura descreve a forma, porém sofre influência de
picos reais muito altos. A área depende da espessura e da densidade.
A largura horizontal, as colunas disponíveis e a proximidade real nas
extremidades do componente são mais informativas neste leiaute.

### Medidas e complexidade

Dados uma referência R e uma estimativa T, `VP=|R∩T|`,
`FP=|T\R|` e `FN=|R\T|`. A precisão vale `VP/(VP+FP)` e o recall vale
`VP/(VP+FN)`. O F1 vale `2VP/(2VP+FP+FN)` e a IoU vale `VP/(VP+FP+FN)`.
A rejeição de gráficos é `|Removidos∩G|/|G|`, com G denotando gráficos
visíveis após a composição. Cobertura horizontal é o número de colunas
ocupadas dividido pela largura da plotagem. Uma lacuna interna entre
colunas ocupadas consecutivas tem comprimento `x[i+1]-x[i]-1`.
Picos, vales e oscilações são analisados por controles, sobreposição ou
igualdade com o raster de referência quando ele existe.

Para `N=HW`, cor, projeções, rotulagem, diagnóstico de separação vertical
e cópias percorrem matrizes de ordem N. A ordenação de `C_c` componentes
custa `O(C_c log C_c)`. Para K passagens de extensão, com
`K<=C_c+1`, um limite adicional é
`O(K Σ_i [H w_i + h_i(1+g_x)(1+g_y)])`, em que `w_i,h_i` são
dimensões dos componentes examinados e `g_x,g_y` são os limites locais.
O primeiro termo conta colunas livres e o segundo cobre as regiões de
busca nos dois extremos. A aplicação preserva todas as máscaras sem
arquivos temporários e usa memória de ordem `N+C_c`.

## 3. Caracterização dos painéis e métodos comparados

| Observação na ROI ou plotagem | Normal | Still | VSD |
|---|---:|---:|---:|
| ROI (largura × altura) | 691 × 243 | 691 × 228 | 691 × 228 |
| Pixels RGB brancos | 116.665 | 109.386 | 100.075 |
| Tripletos RGB distintos | 2.543 | 2.351 | 3.156 |
| V mediano nos pixels da máscara de grade | 237 | 238 | 240 |
| S mediana do traçado na saída | 48 | 48 | 59 |
| S mediana dos candidatos azuis rejeitados | 72 | 69 | 71 |
| Matiz mediano do traçado / rejeitados | 120 / 120 | 120 / 120 | 120 / 120 |
| P05 / mediana / P95 de pixels de saída por coluna | 4 / 5 / 50,6 | 4 / 5 / 29 | 4 / 19 / 84 |
| Altura local observada do traçado final (y mínimo a máximo) | 6–199 | 59–165 | 13–198 |

Os percentis por coluna medem ocupação vertical. Uma coluna num trecho
quase horizontal informa a espessura aparente, ao passo que num pico o
valor inclui a rápida mudança de amplitude dentro da mesma coluna.
A linha de base concentra o maior número de pixels em uma única linha,
respectivamente 567 em y=114, 523 em y=107 e 581 em y=106. Os tons neutros
da grade e seu halo aparecem em faixas finas. O traçado principal em Normal
concentra os transientes mais altos perto de S1 e S2. Still contém um trem
oscilatório intermediário associado ao rótulo SM. VSD apresenta ocupação
acentuada por muito mais colunas, múltiplos picos estreitos próximos e uma
borda lateral direita azulada.

Com `e>=8`, Normal apresenta dez componentes em quatro e em oito
vizinhos. Still e VSD apresentam quatro em ambas as conectividades.
O traçado ocupa 662 colunas na análise exploratória do miolo e os
fragmentos textuais têm caixas de aproximadamente 5–15 × 8–13 (Normal),
16–24 × 11–12 (Still) e 16–31 × 11–12 (VSD). A contagem do Normal
distingue grafemas de “systole” como componentes desconectados.
Esses recortes exploratórios serviram para medir a geometria. O código de
produção calcula a caixa automaticamente, inclusive o topo sem borda
horizontal no VSD e o limite à esquerda da borda azulada no mesmo painel.

| Alternativa avaliada | Ensaio e observação | Decisão e efeito |
|---|---|---|
| Média RGB <235 | Na plotagem, reteve 5.618 / 4.890 / 15.344 pixels da saída final e coincidiu com 8.414 / 7.095 / 6.054 pixels da máscara de grade. | Rejeitada como seleção do traçado. Mistura neutros escuros e sinal, e exclui contornos claros. Intensidade máxima segue útil junto com neutralidade para localizar a moldura. |
| Saturação S≥8 | Incluiu 756 / 575 / 623 pixels azuis posteriormente rejeitados e coincidiu com 6.316 / 5.386 / 17.057 pixels finais. | Rejeitada como critério final. Separa neutros, porém ambos os objetos azuis têm saturações sobrepostas. |
| HSV H em [100,140], S≥8 | Incluiu 748 / 567 / 617 pixels azuis posteriormente rejeitados e coincidiu com os mesmos pixels finais que o limiar de saturação. | Rejeitada para produção. A redução experimental de ruído cromático não resolveu as anotações azuis. |
| Excesso RGB ≥8 ou ≥22 | No Normal, as interseções com os pixels finais caíram para 6.301 e 5.061 de 7.511, respectivamente. Com ≥22, Still chegou a 4.250 de 6.276 e VSD a 14.082 de 19.083. | Limiar de seleção mais baixo. O valor 22 da Etapa 4 permanece adequado ao objetivo de localizar painéis, que requer evidência de distribuição cromática. |
| Excesso RGB ≥1 | Admitiu 498 / 417 / 1.204 candidatos adicionais dentro das plotagens. Entre esses adicionais, 127 / 131 / 229 coincidem com a máscara de grade da produção. | Escolhido ≥2 para reduzir mistura cromática, com risco de excluir franjas quase neutras. O azul no limiar escolhido requer geometria complementar. |
| Projeções globais e projeções locais sem compensar o azul | A 45% de suporte neutro forte, as regiões de linha de base ficaram incompletas nos três painéis. A projeção por coluna também confundiu a faixa lateral e a extremidade do VSD. | Usar suporte forte para limites, projeção compensada pelas oclusões para a grade e espessura típica para separar bordas e réguas fundidas. |
| Componentes com quatro ou oito vizinhos | Nas plotagens oficiais em ≥8, as contagens coincidiram. O sintético com segmentos de um pixel ligados diagonalmente mostrou a necessidade de aceitar contatos de canto. | Usar oito vizinhos e extensão em x. Uma regra pelo maior componente pode coincidir no original, mas perde fragmentos validados no sintético. |
| Área, altura e proporção como regras de corte | As caixas e áreas foram medidas. O trecho alto e fino pode ter pouca área; os traços densos do VSD ocupam muita área. O tamanho do texto não resolve contato de mesma cor. | Usar largura das caixas e proximidade nas pontas. Altura limita a janela de inspeção local da caixa e a tolerância vertical usa a altura do quadro. |
| Detecção de linhas inclinadas, filtros e morfologia | A geometria observada é ortogonal e os testes de grade e conectividade passaram com projeções. | Fora do algoritmo adotado. Evita redesenhar picos ou modificar a espessura observada. Nenhum operador de filtragem espacial foi necessário nesta etapa. |

As comparações por sobreposição com a classificação final descrevem
decisões do algoritmo. A identidade dos pixels oficiais foi avaliada por
inspeção e pontos de controle independentes, com oráculos completos nos
sintéticos.

## 4. Implementação

`preprocess_graph(roi)` em `src/preprocessing.py` valida o tipo,
a forma RGB e a coerência entre caixa e imagem, e retorna
`PreprocessedGraph`. A ROI original é copiada e a propriedade
`ruler_image` devolve uma cópia RGB da faixa temporal em toda a largura,
incluindo a linha inferior e o texto nos extremos. As caixas têm base
zero com final exclusivo e a caixa global soma a origem da ROI. Por
exemplo, Normal começa em (10,5) e a caixa local começa em (22,0), logo
a plotagem começa em (32,5) na figura.

| Parâmetro | Valor e justificativa |
|---|---|
| Excesso de azul e cromaticidade neutra | e≥2 para incluir antialiasing visível, C≤8 para suportar quase-cinza quando falta evidência de azul. |
| Evidência estrutural | V≤245 e suporte de 45% em cada projeção da caixa. Busca linhas longas mesmo com interseções ou margens. |
| Linhas da grade | Pelo menos 60% entre pixels onde o azul não oclui e 12% da linha inteira com evidência neutra. Faixas internas com largura maior que o máximo entre 2 pixels e duas espessuras medianas são descartadas do detector de linhas. |
| Marcas escuras | V≤140 e ligação com a fronteira do quadro por oito vizinhos. A regra aproxima as marcas conectadas a eixos. |
| Componentes iniciais | Largura ≥20% da plotagem. Mais de um componente pode ser retido. |
| Extensão por fragmentos | Pelo menos metade das colunas da caixa deve ampliar a cobertura, com lacuna em x de até 1,5% da largura e desvio em y de até 4% da altura, arredondados com mínimo de um pixel. |
| Aviso de segmentos distintos | Pelo menos duas colunas sucessivas com segmentos separados em y por distância maior que o máximo entre 4 px e 4% da altura. Os pixels permanecem na máscara final. |

O pseudocódigo resume a sequência executada.

```text
validar a ROI e calcular máscaras de frente, azul, neutros e neutros fortes
projetar neutros fortes para achar o fechamento inferior
localizar bordas laterais e inferir topo pela presença das verticais
delimitar a plotagem e restringir candidatos azuis à caixa
projetar neutros dentro do quadro, descontando candidatos azuis na contagem
separar grade interna, bordas, marcas ligadas e fronteiras externas
rotular os candidatos azuis usando oito vizinhos
selecionar todos os componentes com extensão horizontal suficiente
reavaliar fragmentos nas duas direções enquanto a cobertura cresce
marcar colunas de sobreposição separada em altura para revisão
calcular removidos como frente menos traçado e compor saída RGB
retornar cópia original, régua, caixas, máscaras, parâmetros e avisos
```

`_plot_box` agrupa índices consecutivos com `_runs`, usa a faixa horizontal
inferior e estima a espessura típica da linha de fechamento a partir das
outras linhas. Faixas laterais largas são reduzidas para a borda adjacente
à plotagem. A mediana das primeiras observações nas verticais internas
estabelece o topo do VSD quando a linha de fechamento superior está ausente.
`_grid_and_frame` usa `_line_bands` e intersecta as faixas com a cor
neutra. Acima, abaixo e dos lados da plotagem, a máscara de eixos incorpora
o primeiro plano periférico, incluindo números e réguas. `_axis_ticks`
complementa a borda com marcas escuras que a tocam.

`_select_trace` rotula toda a máscara candidata, calcula a extensão em x
e usa `_near_component` para inspecionar pixels reais em cada extremidade
da caixa. A máscara cresce pela união dos componentes aceitos. Se nenhum
componente oferece evidência suficiente, todos os candidatos são
preservados e o aviso torna o limite explícito. Uma anotação unida por
contato cromático pode permanecer inteira. A máscara de incerteza
registra a geometria suspeita quando ela satisfaz o critério de segmentos
separados. Uma ramificação que ocupa somente uma coluna pode passar sem
aviso. O algoritmo mantém as coordenadas e valores dos pixels da curva e
compõe o fundo em branco.

## 5. Resultados oficiais e preservação temporal

Tempos de `preprocess_graph` em memória pelo `perf_counter`, 30 chamadas
por painel após uma de aquecimento, sem leitura, segmentação ou exportação
dentro do intervalo cronometrado.

| Sinal | Cobertura horizontal | Lacuna interna máxima | Pixels RGB retidos | Pixels de grade mascarados | Azul rejeitado (pixels / componentes) | Tempo mín. / med. / máx. |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 668/669 (99,85%) | 0 | 7.511 | 20.601 | 828 / 9 | 29,58 / 36,62 / 43,88 ms |
| Still | 666/669 (99,55%) | 0 | 6.276 | 18.767 | 627 / 3 | 27,72 / 35,40 / 52,53 ms |
| VSD | 668/668 (100%) | 0 | 19.083 | 17.223 | 668 / 3 | 33,69 / 41,35 / 52,07 ms |

As máscaras de eixos e periferia marcaram 20.265, 20.700 e 18.082 pixels.
As máscaras de rejeição interna residual, incluindo anotações e halos
que ficaram fora das faixas de grade, marcaram 2.871, 2.419 e 3.085.
Os totais de remoção foram 43.737, 41.886 e 38.390. Cada traçado final
formou um componente de oito vizinhos. As máscaras de incerteza ficaram
vazias no original, dada a heurística usada. A contagem de componentes
azuis removidos difere da contagem de palavras e de símbolos inteiros.

- **Normal:** a sobreposição mantém a linha de base e pequenas oscilações,
  os transientes e extremos junto a S1 e S2. Os textos S1, S2 e
  “systole” ficaram ausentes na saída. Os seis pontos positivos mantiveram
  o RGB original. Os quatro controles da grade e os três controles de
  texto foram removidos. A última coluna detectada na plotagem não tem
  curva observável.
- **Still:** as oscilações do intervalo SM e as variações intermediárias
  aparecem preservadas em `clean.png`. S1, S2, SM, eixos e rótulos não
  apareceram visualmente no produto limpo. Os oito controles de sinal
  foram preservados, inclusive dois na sequência oscilatória central.
  Os quatro controles de grade e os três de texto foram removidos.
  As três colunas finais do quadro detectado ficaram sem traço.
- **VSD:** a borda direita azulada, os textos S1, S2, VSD, os eixos e a
  grade ficaram ausentes na comparação visual. Onze controles verificaram
  a linha de base, extremos próximos do centro, vales e estruturas mais
  finas. Os quatro controles de grade e os três de texto foram removidos.
  A ocupação densa continua visível sem suavização. A ausência de lacunas
  por coluna permite verificar suporte horizontal, sem medir a separação
  de duas oscilações que compartilham a mesma coluna.

| Sinal | Plotagem local | Plotagem global | Faixa RGB da régua local | Início / fim lidos visualmente |
|---|---|---|---|---|
| Normal | (22,0,691,229) | (32,5,701,234) | (0,228,691,243) | 5,665 / 6,165 s |
| Still | (22,0,691,213) | (32,276,701,489) | (0,212,691,228) | 1,345 / 1,845 s |
| VSD | (20,2,688,214) | (29,533,697,745) | (0,213,691,228) | 1,085 / 1,585 s |

As marcações visuais acima são referências da imagem original. A futura
calibração poderá localizar as posições geométricas dentro das caixas
e conferir os extremos na régua preservada. Nenhum valor em segundos
é usado pelo código. Os limites do quadro são geométricos e podem diferir
alguns pixels dos centros das marcas impressas.

## 6. Validação, regressões e diagnóstico

O oráculo sintético desenha curva, grade, eixos, escalas e textos em arrays
independentes. Depois, compõe a imagem e exclui da classe gráfica de
referência os pixels cobertos pelo traçado. No caso sem contato, foram
674 VP, zero FP, zero FN e 1.760 de 1.760 pixels gráficos rejeitados,
sendo 1.003 de grade, 603 de eixos e marcas, 37 de texto azul e 117 de
texto escuro. A referência de grade tem 1.013 posições sem sinal, das
quais dez são cobertas pelas escalas ao compor o RGB. Precisão, recall, F1 e IoU foram 1,000. As 201 colunas
desenhadas permaneceram ocupadas, com os picos, vales e a sequência
de oscilações preservados em igualdade por pixel.

No ensaio de contato, os 674 VP permaneceram, com 33 FP de texto
conectado e zero FN. Precisão e IoU de 95,33%, recall de 100%,
F1 de 97,61% e rejeição de gráficos de 98,13% (1.732/1.765).
A máscara de incerteza marcou 28 pixels na região onde havia separação
vertical. Esse caso confirma a escolha de preservar o traçado quando o
contato impede separar objetos por conectividade.

O ensaio de cadeia desconectada mostrou uma falha inicial em três pixels
da ponta esquerda. A seleção de uma passagem examinava o fragmento
distante antes de o intermediário entrar na solução. A hipótese foi
reavaliar os fragmentos cuja geometria ainda podia ser admitida. Com
o mesmo raster e os mesmos parâmetros, a iteração até estabilizar
recuperou os três pixels. A execução comparativa de `9ea014f` com
`71300dd` aparece em `fragment_chain_diagnostic.png` local e os dois
sentidos agora são casos de regressão.

| Verificações | Casos | Resultado |
|---|---:|---|
| Grades horizontal e vertical, com curva cruzando ambas | 2 | Grades visíveis eliminadas, pixels da curva preservados. |
| Eixos, marcas, números, texto neutro e azul de mesma cor | 2 | Máscaras corretas nos pixels das camadas de referência. |
| Picos, vales, oscilações, diagonais de um pixel e oráculo completo | 3 | Igualdade de raster e cobertura verificada. |
| Fragmentos pequenos e cadeias em dois sentidos | 3 | Preservação exata, incluindo o contraexemplo corrigido. |
| Texto próximo, texto unido e ruído de cor e cinza | 3 | Texto separado e ruído longe da curva removidos. Contato preservado e sinalizado. |
| Margens, coordenadas, reprodução, entrada original e régua | 3 | Coordenadas locais/globais coerentes, cópias preservadas e marcas extremas presentes. |
| Tipos, formas, caixa inválida e falta de quadro | 6 | Exceções esperadas. |
| Normal, Still e VSD com controles escolhidos na imagem original | 3 | 25 amostras de traçado preservadas, 9 de anotação e 12 de grade removidas. Cada régua foi verificada. |

| Execução na raiz | Coletados | Aprovados | Falhas | Ignorados | Tempo Pytest |
|---|---:|---:|---:|---:|---:|
| `.\.venv\Scripts\python.exe -m pytest -v`, referência inicial | 78 | 78 | 0 | 0 | 2,74 s |
| `.\.venv\Scripts\python.exe -m pytest -q`, referência inicial | 78 | 78 | 0 | 0 | 1,28 s |
| `.\.venv\Scripts\python.exe -m pytest -v`, etapa implementada | 103 | 103 | 0 | 0 | 1,42 s |
| `.\.venv\Scripts\python.exe -m pytest -q`, etapa implementada | 103 | 103 | 0 | 0 | 1,20 s |

Também passaram `python -m compileall -q src tests main.py` e
`python -m pip check` pela mesma `.venv`. Os 57 testes de correlação
e 21 de segmentação passaram novamente. Nenhuma regressão anterior
foi observada. Na validação oficial, falta uma referência densa
independente. A cobertura, os controles e as inspeções não permitem
calcular precisão, recall, F1 ou IoU oficiais.

## 7. Intermediários e limites

`tests/preprocessing_experiments.py` valida o anexo, mede tempos,
exporta PNGs em resolução nativa e registra `preprocessing_metadata.json`.
A pasta `outputs/intermediate/preprocessing/` é ignorada pelo Git.
O comparativo `comparison.png` alinha os três pares de ROI original e
RGB limpo. Cada subpasta `normal/`, `still/` e `vsd/` tem:

| Evidência | Arquivos |
|---|---|
| Imagem de entrada, área e coordenadas | `original_roi.png`, `plot_area.png`, `plot_bounds.png`, `time_ruler.png` |
| Seleção e resultado | `color_mask.png`, `candidate_mask.png`, `trace_mask.png`, `clean.png` |
| Remoção por etapa | `grid_mask.png`, `without_grid.png`, `axis_mask.png`, `annotation_mask.png`, `removed_blue_components.png`, `removed_mask.png` |
| Revisão | `trace_overlay.png`, `removed_overlay.png`, `ambiguous_mask.png` |

A sobreposição usa verde para o traçado retido, vermelho para removidos e
laranja para incerteza. Todos os PNGs das subpastas foram reabertos.
Pixel a pixel, a saída limpa mantém o RGB original nos selecionados e
o fundo branco. O intermediário só de grade conserva as bordas,
escalas e textos para explicar a transformação, e pode exibir halos
fracos fora da máscara de grade. As anotações visíveis aparecem a vermelho
nas sobreposições gerais. Não foi constatado descarte de estrutura nos
pontos oficiais avaliados ou perda visual de segmento, mas pixels de
antialiasing próximo de cinza podem ser descartados. A inspeção permite
confirmar conservação dos grandes eventos e deixa a finura do contorno
como incerteza.

O método depende do leiaute claro com grade aproximadamente ortogonal e
sinal azul. Grades de cor similar ao traçado, recortes que perdem as
bordas, margens que dominam as projeções e textos largos ou muito
misturados ao sinal podem reduzir a qualidade. Uma sobreposição que já
virou um único pixel RGB tem identidade de origem ambígua. Em VSD,
muitas mudanças de amplitude cabem em poucas colunas. O raster limpo
preserva o que está visível e ainda requer calibração e um método que
trate colunas com múltiplos pixels.

Execute os comandos na raiz para regenerar as evidências.

```powershell
.\.venv\Scripts\python.exe -m tests.preprocessing_experiments
.\.venv\Scripts\python.exe -m pytest -q tests/test_preprocessing.py
Get-FileHash -Algorithm SHA256 data/raw/Figure1.png
git check-ignore -v data/raw/Figure1.png outputs/intermediate/preprocessing/comparison.png
```

## 8. Histórico de Git e arquivos

Antes do primeiro commit, foram executados `git status -sb`,
`git remote -v`, `git branch -vv`, `git log` e
`git ls-remote --heads origin`. Para cada mudança da tabela foram
executados `git status --short`, `git diff`, leitura do arquivo novo
quando aplicável, `git add -- <arquivo>`, `git diff --cached`,
`git diff --cached --check`, commit, push, `git status` e
`git rev-parse HEAD`. Os pushes listados retornaram código 0 e, ao fim
de cada um, a branch local estava alinhada com `origin/main`.

A primeira preparação do plano de validação em PowerShell introduziu
CRLF no arquivo inteiro. A verificação do índice impediu o commit.
O arquivo de trabalho foi gravado novamente em UTF-8 e LF, com diff
limitado aos critérios inseridos. Também foi retirada uma linha vazia
ao final na preparação inicial de `preprocessing.py`, detectada pela
mesma verificação. Nenhum desses casos publicou um estado intermediário.

| Hash | Mensagem | Arquivo(s) e justificativa | Push |
|---|---|---|---|
| `eb5d83be36a76531bd6de72296cf581fb788874a` | `docs: define preprocessing acceptance criteria` | `docs/validation_plan.md` · critérios anteriores à implementação | 0 |
| `e59f5dc69f836cb51ef0d59bb0cd79ef5e8b245f` | `feat: locate the plotting frame from neutral projections` | `src/preprocessing.py` · limites automáticos pelas projeções | 0 |
| `d51cc491ffd789040a5879253f7d592f5a6a8418` | `feat: detect grid and frame pixels without erasing crossings` | `src/preprocessing.py` · separar linhas neutras e cruzamentos coloridos | 0 |
| `7ca668c5cbec3b21a0eae520d72f033da34e0510` | `feat: distinguish waveform components from blue annotations` | `src/preprocessing.py` · selecionar componentes por continuidade | 0 |
| `9e54cc6c2c06d46dfd52809e20c31176ff37d163` | `feat: expose cleaned graph masks and preserve the original ruler` | `src/preprocessing.py` · expor máscaras, RGB limpo e régua | 0 |
| `49648e1d04c01a5471c870ace5e79152da82123c` | `test: verify graphical removal against independent raster layers` | `tests/test_preprocessing.py` · ensaios com raster independente | 0 |
| `9ea014fae3df3ac8e50f46cc6bbddf6b71841127` | `test: cover disconnected traces, annotation contact and temporal metadata` | `tests/test_preprocessing.py` · contato, ruído, margens, entrada e tempo | 0 |
| `71300dd6e62389d238f3346a44f4c9b27e547987` | `fix: retain chains of adjacent waveform fragments` | `src/preprocessing.py`, `tests/test_preprocessing.py` · corrigir a perda de cadeia de três pixels e validar ambos os sentidos | 0 |
| `362bcf700f0e6098ba2e4881ac60ddfea673904b` | `test: validate independent landmarks on all three official graphs` | `tests/test_preprocessing.py` · pontos de controle nas três ROIs oficiais | 0 |
| `92ef21eb61517720c144d3a0351debf326eebf5f` | `feat: export local preprocessing masks and comparison` | `tests/preprocessing_experiments.py` · exportar imagens e metadados locais | 0 |
| `ff58bd2a292934fe85128ae28f988c76282a4759` | `test: record color and connectivity comparisons for each graph` | `tests/preprocessing_experiments.py` · documentar comparações de cor e conectividade | 0 |
| `14f362403ab5a5888fed4fa631fde6939395a617` | `docs: record evidence for grid and annotation removal` | `docs/requirements.md` · rastrear R06, R07 e evidência parcial de R15 | 0 |
| `b815eae863268f16f87c0272222683c1393abcee` | `docs: mark graphical preprocessing complete for the official panels` | `docs/implementation_plan.md` · registrar resultados e limites da etapa | 0 |
| `8aa258f562eac80fad334dbadec9e5b8317920b4` | `docs: record executed preprocessing validation` | `docs/validation_plan.md` · registrar V03 a V05 executados | 0 |
| `2abb1421e8c1f7819db465c8e7fe965ff43de32c` | `docs: explain how to reproduce graphical preprocessing` | `README.md` · reproduzir testes e intermediários | 0 |
| `1b96038ded56e67146e4a7ae3d1ef089784c8a36` | `docs: count visible grid pixels after axis overlap` | `docs/validation_plan.md` · contabilizar somente a grade visível após sobreposição de eixos | 0 |

Os resultados locais e a Figure1.png permanecem fora do índice. O hash do
commit deste relatório é reportado no encerramento depois do push e da
verificação de HEAD local e remoto.

## 9. Perguntas para apresentação

| Pergunta | Resposta |
|---|---|
| Por que a cor sozinha é insuficiente? | Texto e curva exibem matizes iguais e saturações sobrepostas. No sintético eles têm exatamente o mesmo RGB. |
| Como distinguir textos azuis e traçados azuis? | Os glifos oficiais são componentes estreitos e separados. O sinal percorre grande parte do eixo x e fragmentos plausíveis prolongam essa cobertura. |
| Como tirar a grade preservando cruzamentos? | Localizar as faixas pela densidade de cinzas e intersectá-las com a máscara neutra. Pixels azuis observados num cruzamento são candidatos do traçado. |
| O que é um componente conexo? | É um conjunto maximal de pixels ligados por caminhos de vizinhança. Oito vizinhos incluem contatos diagonais. |
| Por que preservar picos, vales e oscilações rápidas? | Eles registram mudanças de amplitude na imagem. Diminuir ou espalhar esses eventos muda o raster que será usado posteriormente para extração. |
| Como encontrar eixos e escalas? | Projetar a estrutura neutra nos dois eixos, identificar a borda de fechamento e distinguir as margens. Marcas escuras unidas à fronteira entram na mesma região de exclusão. |
| Como demonstrar que é automático? | Executar partindo da Figure1.png íntegra, sem dados de referência da avaliação. O teste desloca as margens e verifica as caixas e a mesma curva. |
| O que acontece quando um texto encosta na curva? | Podem formar um único componente. A regra conservadora mantém a conexão. Colunas com separação vertical suficiente ganham aviso, como no ensaio sintético. |
| Por que VSD é mais difícil? | Ocupa mais linhas por coluna e tem transientes muito próximos e uma borda azulada. Usar um limite de densidade ou uma única linha por coluna poderia perder informação. |
| Como avaliar a remoção e a preservação? | No sintético, comparar com camadas prévias independentes. No oficial, inspecionar sobreposições e pontos independentes, medir suporte horizontal e registrar incerteza. |
| O que foi guardado para o tempo? | ROI RGB integral, origem global, caixas da plotagem e régua RGB com ambos os extremos. A leitura de segundos fica para a Etapa 7. |
| Quais são as limitações fundamentais? | Um raster funde partes da grade, curva e texto. A cor e a conectividade de um pixel não recuperam a ordem entre camadas, e múltiplas amplitudes podem cair na mesma coluna. |
| Onde entra a correlação própria? | A separação desta etapa usa projeções e rotulagem. Na Etapa 6, filtros espaciais devem chamar a correlação do grupo. |

R06 e R07 foram verificados nos três painéis oficiais, com suporte
quantitativo e visual. R15 recebeu evidências locais. A Etapa 6 do plano
trata da filtragem espacial com a correlação validada e depende de
autorização correspondente.
