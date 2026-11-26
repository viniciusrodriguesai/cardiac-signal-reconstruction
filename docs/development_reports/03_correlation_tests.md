# Relatório 03 — Testes unitários e validação experimental da correlação

## 1. Identificação e objetivo

| Campo | Registro |
|---|---|
| Projeto | cardiac-signal-reconstruction |
| Instituição e disciplina | UFPB, Introdução ao Processamento Digital de Imagens |
| Período e professor | 2026.2, professor Leonardo |
| Etapa e data | 3 — Validação da correlação, 26/11/2026 (UTC−03) |
| Prazo oficial | 30/11/2026 |
| Ambiente | Windows 10.0.26200.0, PowerShell, Intel Core i5-1235U, Python 3.11.0 da `.venv` |
| Bibliotecas utilizadas | NumPy 2.2.6, Pytest 8.4.2, Pillow 12.0.0, Matplotlib 3.10.7 |
| Base Git | `0d8060daa88c9834e58bca0064fcae52eb83c20b` em `main`, igual ao remoto na abertura |

A Etapa 3 validou o contrato de `correlate2d` com 57 casos sintéticos e
14 ensaios sobre os dois anexos oficiais em resolução integral. A suíte cobre
o operador implementado na Etapa 2. Os filtros aqui são máscaras de ensaio
que permitem observar o operador em imagens reais. O desenvolvimento do
pipeline permanece reservado às etapas posteriores.

## 2. Materiais, requisitos e matemática

| Material consultado | Aplicação na validação |
|---|---|
| Especificação oficial, pp. 1–2, sobretudo p. 1, §2, Requisito 1 | Define correlação espacial própria, máscara arbitrária, saída com zero padding e ensaio nos anexos. |
| Slides, pp. 191–199 | Produto interno em cada janela, extensão por zeros e filtro de média. |
| Slides, pp. 201–205 | Suavização e Gaussiana 2D, base para a aproximação discreta usada no teste. |
| Slides, pp. 223–230 | Máscaras de Sobel e exemplos de vizinhanças nas pp. 227–229. |
| Slides, pp. 273–289 | Deslocamentos, linearidade e efeito do rebatimento da máscara. |
| Relatórios das Etapas 1 e 2 | Procedência, SHA-256, decisões de âncora, contrato de tipos e oráculos preliminares. |

Páginas físicas contadas a partir de 1. Os PDFs foram extraídos com
`pdftotext -layout -enc UTF-8`. As duas páginas oficiais e as páginas
192, 193, 203, 204, 226–229, 282, 288 e 289 dos slides foram também
conferidas em renderizações de `pdftoppm`. Referências e inventário estão
no [Relatório 01](01_project_setup.md) e na [matriz de requisitos](../requirements.md).

Para imagem de altura $H$ e largura $W$, máscara de $m$ linhas e $n$ colunas
e índices de base zero, define-se $a=\lfloor m/2\rfloor$ e $b=\lfloor n/2\rfloor$.
A imagem estendida $I_0$ vale zero fora de $[0,H)\times[0,W)$.

$$
g[i,j]=\sum_{u=0}^{m-1}\sum_{v=0}^{n-1}h[u,v]I_0[i+u-a,j+v-b].
$$

A saída tem um valor por posição de $I$. Cada coeficiente entra na soma em
sua orientação original, sem divisão por área ou norma. Para uma máscara
2×4, a âncora é (1,2) e o preenchimento é de 1 acima, 0 abaixo, 2 à
esquerda e 1 à direita. A escolha da segunda posição central em eixos pares
é uma convenção do projeto. O zero padding prevalece nos ensaios em relação
aos exemplos dos slides que consideram somente janelas interiores.

## 3. Estratégia e resultados dos testes unitários

Os oráculos são matrizes literais obtidas à mão, identidades analíticas
ou exceções definidas pelo contrato. A igualdade vale para os exemplos com
inteiros ou frações binárias exatamente representáveis. O produto decimal
usa `rtol=1e-12` e `atol=1e-12`. Nos ensaios oficiais, a tolerância
absoluta de `1e-12` compara uma soma com até nove produtos, com escala
da ordem de centenas. Nenhuma rotina pronta de convolução ou correlação
participa dos oráculos ou ensaios.

Em cada linha das tabelas abaixo, a matriz ou propriedade prevista foi
confirmada na execução. O teste de contrato confere classe, argumento e
trecho que identifica a causa. Os testes estão em
[tests/test_correlation.py](../../tests/test_correlation.py).

| Caso | Entrada e cálculo independente | Esperado e confirmado |
|---|---|---|
| Identidade 1×1 e 3×3 (2) | Em `[[0,2,-3],[4,5,6]]`, o único peso 1 fica na âncora. | `[[0,2,-3],[4,5,6]]` nas duas variantes. |
| Zero 1×1, 2×4 e 3×3 (3) | `[[1,-2,3],[4,5,-6]]` multiplicada por pesos todos nulos. | `[[0,0,0],[0,0,0]]` em cada forma. |
| Escalar com sinal, booleano e escala de float64 (3) | `[[-3,2,0]]` com −2. `[[True,False]]` com True. `[[2**-500,2**500]]` com 2. | `[[6,-4,0]]`, `[[1,0]]` e `[[2**-499,2**501]]`. Todas em float64. |
| Decimal (1) | `[[0.1]]` com `[[0.2]]` tem resultado decimal exato 0,02. | `[[0.02]]` dentro da tolerância para arredondamento binário. |
| Constante com cantos, bordas e centros (1) | Imagem 3×4 preenchida com 2 e máscara 3×3 de uns. Há 4, 6 e 9 amostras válidas, respectivamente. | `[[8,12,12,8],[12,18,18,12],[8,12,12,8]]`, com forma 3×4. |
| Assimétrica par 2×2 (1) | `I=h=[[1,2],[3,4]]`. Com âncora (1,1), os cantos usam vizinhanças diferentes. | `[[4,11],[14,30]]`. |
| Retangular 2×4 (1) | `I=[[1,2,3],[4,5,6]]`, `h=[[1,0,0,-1],[2,0,3,0]]`. Em (0,2), $2\cdot1+3\cdot3=11$. Em (1,2), $1\cdot1+4\cdot2+6\cdot3=27$. | `[[3,6,11],[10,12,27]]`. |
| Retangular 2×3 com frações e sinais (1) | `I=[[1.5,-2,0.5],[3,0.25,-1]]`, `h=[[0.5,-1,2],[-2,0.25,1.5]]`. Em (0,0), $1,5\cdot0,25-2\cdot1,5=-2,625$. | `[[-2.625,-2.75,4.125],[-4.375,-3.6875,-2.25]]`. As seis contas estão no [Relatório 02](02_correlation.md). |
| Imagem linha e coluna (2) | `[1,2,4]` e pesos `[-1,0,2]`, em 1×3 e na transposta 3×1. As somas são $0+4$, $-1+8$, $-2+0$. | `[[4,7,-2]]` e `[[4],[7],[-2]]`, preservando as formas. |
| Máscara maior que a imagem (2) | `I=[[1,2],[3,4]]` com máscaras de uns 3×5 e 5×3. As quatro amostras válidas estão presentes em cada janela. | `[[10,10],[10,10]]` em ambos os casos. |
| Imagem com um pixel (1) | `[[7]]` com `[[1,2,3],[4,5,6],[7,8,9]]`. Só o coeficiente 5 multiplica um pixel válido. | `[[35]]`. |
| Linearidade na imagem (1) | Com `h=[[1,2],[3,4]]`, use `A=[[1,2],[3,4]]` e `B=[[0,-1],[2,1]]`. `2A-3B=[[2,7],[0,5]]`. | `T(2A-3B)=2T(A)-3T(B)=[[8,34],[4,36]]`, inclusive nas bordas. |
| Preservação dos operandos (2) | Vistas em float64, com `I=[[2,1],[4,3]]` após inverter colunas e `h=[[1,3],[2,4]]` após transpor. Cada vista é exercitada com e sem permissão de escrita. | `[[8,8],[22,25]]`. Entradas e permissões preservadas. Saída em memória independente. |
| Inteiros uint8 (1) | `I=h=[[255,255]]` em uint8. Produto $255^2=65.025$ e soma de dois produtos $130.050$. | `[[65025,130050]]` em float64. |
| Overflow float64 (2) | `[[1e308]]` com `[[2]]` estoura no produto. `[[1e308,1e308]]` com `[[1,1]]` estoura na soma de produtos finitos. | `OverflowError` nos dois casos. |

Na assimétrica 2×2, o canto superior esquerdo usa apenas $1\cdot4=4$.
No superior direito os termos válidos são $1\cdot3+2\cdot4=11$,
e no inferior esquerdo são $1\cdot2+3\cdot4=14$. A janela completa dá
$1\cdot1+2\cdot2+3\cdot3+4\cdot4=30$. Com os coeficientes invertidos
sobre a mesma janela, a soma seria 20. Na linearidade, a expansão distribui
cada peso sobre $2A_0-3B_0$. Por soma direta,
`T(A)=[[4,11],[14,30]]` e `T(B)=[[0,-4],[8,8]]`. A igualdade com a
matriz literal impede que duas respostas erradas iguais passem juntas.

### 3.1. Contrato de entrada (28 casos)

Cada valor inválido representa dois casos. Ele entra uma vez em
`imagem` e uma vez em `mascara`, com a outra entrada igual a `[[1]]`.

| Entrada inválida | Exceção esperada e obtida |
|---|---|
| Forma (0,2) e forma (2,0), em dois pares de casos | `ValueError`, matriz sem linhas ou colunas. |
| Escalar 4, vetor `[1,2]` e volume (2,2,3), em três pares | `ValueError`, número de dimensões. |
| Lista irregular `[[1,2],[3]]` | `ValueError`, matriz retangular exigida. |
| `[[NaN]]`, `[[+Inf]]` e `[[-Inf]]`, em três pares | `ValueError`, finitude exigida. |
| Texto `[["1"]]`, complexo `[[1+2j]]`, array de `object` contendo 1, `[[None]]` e array `datetime64[D]`, em cinco pares | `TypeError`, valores reais ou booleanos exigidos. |

### 3.2. Exemplos direcionais de Sobel (5 casos)

Cada caso compara as duas respostas assinadas na posição (1,1). A máscara
horizontal mede variação entre linhas e destaca bordas horizontais.
A vertical mede variação entre colunas e destaca bordas verticais.

| Vizinhança das pp. 227–229 | Horizontal, vertical esperados e obtidos |
|---|---|
| Três linhas `[10,10,10]` | 0, 0 |
| Três linhas `[0,10,10]` | 0, +40 |
| `[[10,10,10],[0,10,10],[0,0,10]]` | −30, +30 |
| `[[10,10,10],[10,10,10],[0,0,0]]` | −40, 0 |
| Três linhas `[10,10,0]` | 0, −40 |

No caso diagonal, as somas ponderadas de baixo e de cima são 10 e 40.
As da direita e da esquerda são 40 e 10. A diferença em cada eixo
produz −30 e +30, respectivamente.

| Comando executado na raiz | Coletados | Aprovados | Reprovados | Ignorados | Tempo Pytest | Retorno |
|---|---:|---:|---:|---:|---:|---:|
| `.venv/Scripts/python.exe -m pytest -v` | 57 | 57 | 0 | 0 | 0,35 s | 0 |
| `.venv/Scripts/python.exe -m pytest -q` | 57 | 57 | 0 | 0 | 0,33 s | 0 |

As duas linhas são execuções da mesma suíte, com 57 casos distintos e
114 execuções de casos somadas. Os ensaios oficiais são executados à parte
por comando explícito, para permitir a suíte rápida em cópias do repositório
sem acesso aos anexos. O comando experimental exige os dois arquivos.
Uma ausência ou divergência de integridade interrompe esse comando.

## 4. Experimentos com os anexos oficiais

### 4.1. Integridade e preparação

Tamanho em bytes e SHA-256 foram conferidos antes de iniciar os ensaios
contra o inventário da Etapa 1. Pillow conferiu formato, modo, dimensões,
quadro único, `verify()` e decodificação completa com `load()`.

| Anexo local | Formato e modo | Altura × largura | Bytes | SHA-256 |
|---|---|---:|---:|---|
| `Shapes.png` | PNG RGB | 400×800 | 4.558 | `b2fe5f8d2935673e89ad587f0ee1096bcdb152ca328b0a35d51e79edd5c4c69d` |
| `testpat.1k.color2.tif` | TIFF RGB | 1024×1024 | 263.204 | `57ae2162d0fb1faf347cb05871fc459882f26767d6d3533321f0c632770443b4` |

Foi adotada a conversão RGB → `L` do Pillow para fornecer uma matriz 2D
`uint8` por imagem, seguindo o contrato e mantendo o custo de uma única
chamada por máscara. A conversão pondera R, G e B aproximadamente por
0,299, 0,587 e 0,114. Os originais são preservados para comparação visual.
No TIFF, transições cromáticas de luminância semelhante podem ter resposta
fraca em cinza. As duas entradas em cinza têm faixa [0,255]. Todas as
máscaras, os produtos, as somas e as respostas são em `float64`.

### 4.2. Máscaras e previsões

| Máscara | Dimensões e coeficientes | Comportamento esperado |
|---|---|---|
| Identidade 1×1 | `[[1]]` | Igualdade pixel a pixel com a entrada em cinza. |
| Identidade 3×3 | `[[0,0,0],[0,1,0],[0,0,0]]` | Mesma identidade com nove produtos por pixel. |
| Média | 3×3, todos os pesos iguais a 1/9 | Atenuação de detalhes finos, valores constantes preservados no interior e redução de intensidade junto à moldura clara pelo zero padding. |
| Gaussiana | 3×3, `[[1,2,1],[2,4,2],[1,2,1]] / 16` | Aproximação binomial, com maior peso no centro. Suaviza detalhes e preserva regiões constantes internas. |
| Sobel horizontal | 3×3, `[[-1,-2,-1],[0,0,0],[1,2,1]]` | Resposta positiva se a parte de baixo da janela for mais clara, negativa se for mais escura. |
| Sobel vertical | 3×3, `[[-1,0,1],[-2,0,2],[-1,0,1]]` | Resposta positiva se a direita for mais clara, negativa se for mais escura. |
| Assimétrica | 2×4, `[[0,0,0,0],[0,0,0,1]]` | O valor de saída vem da coluna $j+1$ na mesma linha. A imagem parece deslocada um pixel à esquerda e a última coluna é zero. |

Para cada anexo e máscara, o programa fez uma chamada completa a
`correlate2d`. Em seguida verificou forma, tipo, finitude e faixa
teórica em toda a saída. Identidades e deslocamento assimétrico foram
comparados em todos os pixels. Nas sete máscaras por anexo, a grade
de 7 posições por eixo inclui bordas, pontos adjacentes às bordas,
centro e posições intermediárias. Aos 49 pontos somam-se as posições
de mínimo e máximo quando novas. Um oráculo escalar soma a interseção
da janela com a imagem, usando índices válidos e `math.fsum`. Ele
dispensa a matriz estendida da implementação e serve só para verificar
os pontos da grade e extremos. As aplicações dos filtros foram feitas
exclusivamente pela função do grupo.

### 4.3. Medições observadas

Cada tempo mede apenas uma chamada integral a `correlate2d`, com
`perf_counter`. A leitura, a conversão para cinza, o oráculo, a exportação
e a renderização ficaram fora da medição. Os mínimos, máximos e erros
abaixo vêm dos arrays brutos. Cada máscara passou nos critérios da seção 4.2.

| Imagem | Máscara | m×n | Mínimo a máximo | Produtos escalares | Segundos | Pontos | Erro abs. máx. |
|---|---|---|---:|---:|---:|---:|---:|
| Shapes | identidade 1x1 | 1×1 | 0 a 255 | 320.000 | 0,183269 | 50 | 0 |
| Shapes | identidade 3x3 | 3×3 | 0 a 255 | 2.880.000 | 0,835942 | 50 | 0 |
| Shapes | media | 3×3 | 0 a 255,00000000000003 | 2.880.000 | 3,392683 | 50 | 2,842 × 10⁻¹⁴ |
| Shapes | gaussiana | 3×3 | 0 a 255 | 2.880.000 | 3,419643 | 50 | 0 |
| Shapes | sobel horizontal | 3×3 | -1020 a 1020 | 2.880.000 | 2,634748 | 50 | 0 |
| Shapes | sobel vertical | 3×3 | -1020 a 1020 | 2.880.000 | 2,814833 | 49 | 0 |
| Shapes | assimetrica | 2×4 | 0 a 255 | 2.560.000 | 1,868506 | 49 | 0 |
| TIFF | identidade 1x1 | 1×1 | 0 a 255 | 1.048.576 | 1,828911 | 51 | 0 |
| TIFF | identidade 3x3 | 3×3 | 0 a 255 | 9.437.184 | 10,286007 | 51 | 0 |
| TIFF | media | 3×3 | 0 a 255,00000000000003 | 9.437.184 | 10,510212 | 51 | 2,842 × 10⁻¹⁴ |
| TIFF | gaussiana | 3×3 | 0 a 255 | 9.437.184 | 10,357424 | 51 | 0 |
| TIFF | sobel horizontal | 3×3 | -1020 a 1020 | 9.437.184 | 10,748592 | 51 | 0 |
| TIFF | sobel vertical | 3×3 | -1020 a 1020 | 9.437.184 | 10,037341 | 51 | 0 |
| TIFF | assimetrica | 2×4 | 0 a 255 | 8.388.608 | 8,988562 | 50 | 0 |

As 704 verificações pontuais concordaram com o oráculo dentro da tolerância.
O máximo da média, 255,00000000000003, foi preservado no arquivo numérico.
A diferença em relação a 255 decorre do arredondamento de `1/9` e das
somas sucessivas. As demais máscaras tiveram igualdade exata nos pontos
verificados.

- **Identidades.** A entrada em cinza permaneceu igual em toda a imagem.
  No TIFF, as diferenças entre os quadros RGB e cinza vêm da conversão de
  canais. A correlação com identidade preservou os níveis resultantes.
- **Média.** Os contornos geométricos de Shapes ficaram suavizados e a
  moldura branca perdeu intensidade junto à borda. O canto (0,0) tem
  quatro pixels válidos de valor 255, logo $4\cdot255/9=113,333\ldots$,
  observado como 113,33333333333333. No TIFF, os padrões alternados finos
  perderam contraste. No mesmo canto, a soma válida é $149+150+150+149$,
  dando $598/9$ e observado 66,44444444444443.
- **Gaussiana.** As transições nos desenhos ficaram suaves, com maior peso
  nas amostras centrais. No canto de Shapes, os pesos válidos somam $9/16$,
  e a resposta é 143,4375. No canto do TIFF, a soma ponderada é
  $(4\cdot149+2\cdot150+2\cdot150+149)/16=84,0625$, igual à medida.
  O padrão fino do TIFF continua visível com contraste atenuado.
- **Sobel horizontal.** A base do triângulo e as linhas superior e inferior
  do quadrado aparecem em Shapes. No TIFF, destacam-se mudanças entre
  linhas e faixas horizontais. Em Shapes, a primeira linha branca, longe
  dos cantos, produz +1020 e a última −1020 pela extensão por zeros.
- **Sobel vertical.** As laterais do quadrado e as diagonais aparecem em
  Shapes. No TIFF, aparecem divisões verticais e padrões de barras.
  Cada máscara tem pesos positivos de soma 4 e negativos de soma −4,
  portanto ambas atingem o limite ±1020 observado em cada anexo.
- **Assimétrica.** A relação de deslocamento e a coluna final nula foram
  confirmadas pixel a pixel nos dois anexos. No canto do TIFF, por exemplo,
  a resposta 150 vem de (0,1), enquanto o próprio canto vale 149.
  Nos painéis, a coluna final aparece como uma linha escura.

### 4.4. Arquivos locais e escalas visuais

[tests/correlation_experiments.py](../../tests/correlation_experiments.py)
gerou 14 painéis PNG, 14 matrizes NPY e `medicoes.json`, todos em
`outputs/intermediate/correlation_tests/`. Cada painel mostra original
RGB, entrada em cinza, imagem processada, coeficientes e mapa da resposta.
A escala de intensidade é fixa em [0,255]. Em Sobel a imagem processada
mostra o módulo da resposta individual em [0,1020]. A resposta assinada
usa uma escala divergente em [−1020,1020]. Essas escalas são do Matplotlib.
O mapeamento de cores e o arredondamento do texto da figura são apenas
para exibição. Cada NPY é o array `float64` integral, com sinal e precisão
da resposta, e foi comparado por igualdade depois de reaberto.

Os 14 painéis foram revisados em folhas de contato locais, inclusive as
legendas, as direções de Sobel e a coluna nula do deslocamento.
O índice Git contém somente os marcadores `.gitkeep` nas pastas de dados,
referências e saídas.

## 5. Desempenho

Os laços realizam $HWmn$ produtos e o mesmo número de adições,
totalizando aproximadamente $2HWmn$ operações aritméticas, além de
indexação, validação, cópia e alocação. A ordem de crescimento é
$\Theta(HWmn)$, portanto também $O(HWmn)$. O maior ensaio individual fez
9.437.184 produtos. O TIFF tem 3,2768 vezes a quantidade de pixels de
Shapes. Para a média 3×3, a razão observada foi 3,10× (10,510 s / 3,393 s).
Para Gaussiana, foi 3,03× (10,357 s / 3,420 s).

No TIFF, aumentar a janela da identidade de 1×1 para 3×3 multiplica por 9
o número de produtos. O tempo aumentou 5,62× (1,829 s para 10,286 s).
Na assimétrica 2×4 são oito produtos por pixel, inclusive com coeficiente
zero, e o tempo no TIFF foi 8,989 s. Uma janela simétrica, esparsa ou com
pesos zero continua percorrendo todos os coeficientes. Os tempos das
máscaras 3×3 oscilam apesar da contagem igual de operações, principalmente
em Shapes (0,836 a 3,420 s). Uma medição por par imagem–máscara em ambiente
Windows sem isolamento de carga registra o custo observado e tem variação de
escalonamento/carga. Essa amostra não isola uma causa para a diferença.

O total foi 15,150 s em Shapes e 62,757 s no TIFF, ou 77,907 s de correlação
para 73.903.104 produtos e o mesmo número de adições. Cada experimento
completo levou menos de 11 s. As 14 aplicações foram executadas com
resolução integral, sem reduzir o tamanho das entradas ou alterar os laços.

## 6. Comandos, problemas e limites

```powershell
.venv/Scripts/python.exe -m tests.correlation_experiments
.venv/Scripts/python.exe -m pytest -v
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m compileall -q src tests main.py
.venv/Scripts/python.exe -m pip check
git diff --exit-code 0d8060d -- src main.py requirements.txt
git check-ignore -v data/test_images/Shapes.png data/test_images/testpat.1k.color2.tif outputs/intermediate/correlation_tests/result.npy
git ls-files data docs/references outputs
```

A compilação e a comparação com a base retornaram 0. `pip check`
retornou `No broken requirements found.` A leitura de todos os NPY
confirmou a correspondência de mínimos, máximos, tipos e formas com o
JSON. O inventário local após os ensaios confirmou os sete SHA-256 da
Etapa 1. A revisão de `src/correlation.py`, com conferência por AST dos
quatro laços, confirmou que os filtros usam a implementação espacial
do grupo.

Na preparação, a saída do primeiro `Get-Content` mostrou acentos
incorretos. A leitura foi repetida em UTF-8. Poppler avisou sobre fontes
`Symbol` e `ArialUnicode`. O texto extraído foi conferido junto com as
páginas renderizadas. Os testes da correlação não revelaram defeito
funcional e o operador da Etapa 2 não precisou de correção. O arredondamento
da média foi observado e documentado como propriedade de float64.

Os hashes verificam consistência com o inventário local da Etapa 1.
A validação pontual nas máscaras de suavização e Sobel tem cobertura de
regiões e extremos, distinta da comparação integral feita nas identidades
e no deslocamento. As medições são de uma máquina e uma chamada por par.
Converter para cinza restringe o experimento às intensidades resultantes.
O propósito destes anexos é validar R01–R04. A qualidade de um filtro sobre
traçados cardíacos requer evidências das etapas correspondentes.

## 7. Rastreabilidade acadêmica e conclusão

| Requisito | Evidência da conclusão na Etapa 3 |
|---|---|
| R01 | Oráculos de soma sem divisão, pesos variados, tamanhos pares e ímpares, linearidade e precisão. |
| R02 | Revisão do código da Etapa 2, quatro laços espaciais e todas as chamadas de filtro passando por `correlate2d`. |
| R03 | Igualdade de formas, verificação de centro, bordas e cantos, âncora par e moldura dos anexos. |
| R04 | Dois anexos locais íntegros, sete máscaras por anexo em resolução integral, evidências numéricas e revisão dos 14 painéis. |

R01–R04 foram atendidos com as 57 aprovações no Pytest e os 14 ensaios
completos nos anexos. Os requisitos de segmentação, limpeza, filtragem
definitiva, extração e áudio permanecem destinados às etapas autorizadas
correspondentes.

## 8. Preparação da equipe para a defesa

| Pergunta | Resposta |
|---|---|
| Como mostrar que a máscara manteve a orientação? | Refazer a conta 2×2 de 30 e mostrar que a reflexão dá 20 sobre a mesma janela. No anexo, apontar para o deslocamento de um pixel à esquerda e a última coluna nula. |
| Como explicar a diferença de centro, borda e canto? | Com uma constante 2 e máscara de uns 3×3, existem 9, 6 e 4 contribuições válidas, resultando em 18, 12 e 8. |
| A média usa pesos que somam 1. O operador ainda é não normalizado? | Sim. O chamador fornece os pesos da média. O operador apenas soma os produtos e aplica quaisquer coeficientes do mesmo modo. |
| Por que o Sobel produz sinal positivo e negativo? | Cada máscara subtrai duas somas ponderadas em lados opostos. A ordem da subtração transmite o sentido da transição. O módulo no PNG oculta o sinal, preservado no NPY e no mapa divergente. |
| Como separar arredondamento de overflow? | Um pequeno desvio por arredondamento é aceito com tolerância explícita. Quando um produto ou soma sai da faixa representável em float64, exige-se `OverflowError`. |
| Como provar que os critérios são independentes? | Mostrar matrizes e contas manuais. Nos anexos, explicar o oráculo escalar com recorte por índices válidos e `math.fsum`, além das igualdades analíticas integrais. |
| Por que o TIFF demora mais? | A quantidade de pixels é 3,2768× maior e cada pixel percorre todos os coeficientes. Explicar a ordem $O(HWmn)$ e o custo fixo por pixel que afeta a razão observada entre máscaras. |
| Por que preservar os NPY? | Permitem recuperar os valores assinados e fracionários sem a escala visual do PNG. |

Para demonstrar o trabalho, cada integrante deve conseguir refazer o canto
de Shapes para a média, a janela assimétrica 2×2 e a vizinhança diagonal do
Sobel, além de explicar as faixas visuais e reproduzir os comandos da seção 6.


## 9. Histórico Git e verificações de publicação

A abertura incluiu `git status --short --branch`, `git remote -v`,
`git branch -vv`, `git log -12 --oneline`, `git ls-remote origin refs/heads/main`
e `gh repo view --json visibility,nameWithOwner`. O repositório confirmado
foi `viniciusrodriguesai/cardiac-signal-reconstruction`, privado, na branch
`main` com upstream `origin/main`.

Para cada alteração foram executados `git status --short`, `git diff`,
leitura integral do arquivo novo quando aplicável, `git add -- <arquivo>`,
`git diff --cached`, `git commit -m "<mensagem>"`, `git push` e `git status`.
Foram conferidos `git diff --check`, o diff do índice e a mensagem de
atualização `main -> main` de cada push. Os commits dos testes rodaram a
suíte após cada incremento. O executor experimental foi compilado e teve
a execução integral e seus artefatos verificados. A documentação foi
conferida contra as saídas observadas. Na primeira preparação do relatório,
`git diff --cached --check` apontou uma linha em branco no fim do arquivo.
O staging desse arquivo foi desfeito seletivamente, a linha foi retirada
e o ciclo foi repetido com sucesso antes do commit do relatório.

| Hash | Mensagem | Arquivo | Alteração e verificação | Código do push |
|---|---|---|---|---:|
| `70a5bf919d6c175db569b7bc5cd20232db590c3a` | `test: verify identity kernels` | `tests/test_correlation.py` | Identidades 1×1 e 3×3 · 2 casos aprovados | 0 |
| `7fd7b353f5a4f7d212f432ab21c61976aa350ee1` | `test: verify zero kernels` | `tests/test_correlation.py` | Pesos zero em três formas · 5 casos aprovados | 0 |
| `49d7f5e62bc5d229a3acfb441ec8832e5658f9a8` | `test: verify scalar kernels and real precision` | `tests/test_correlation.py` | Escalar, booleanos, escalas e frações · 9 casos aprovados | 0 |
| `facfd7e249800d70ff1e8bfb3cd3dd428e477cca` | `test: verify zero padding at image boundaries` | `tests/test_correlation.py` | Contagem de vizinhos nas margens · 10 casos aprovados | 0 |
| `22a8223062575587b6f6df2ed4eab10b2672b82c` | `test: validate asymmetric kernel orientation` | `tests/test_correlation.py` | Âncora par e orientação · 11 casos aprovados | 0 |
| `bc3e7f6dc39a8441bcab62d71e6e305aae9fc75f` | `test: validate rectangular kernels and degenerate image shapes` | `tests/test_correlation.py` | Formas retangulares e entradas degeneradas · 18 casos aprovados | 0 |
| `2aae6e054749f29b1cd308e8883cb2b51843266e` | `test: validate correlation linearity` | `tests/test_correlation.py` | Combinação linear com oráculo literal · 19 casos aprovados | 0 |
| `b9f3cf9e61ac9d22187e03def4df152c5fbaff18` | `test: verify input preservation and independent output` | `tests/test_correlation.py` | Integridade dos operandos e independência da saída · 21 casos aprovados | 0 |
| `6e3fb430d95d208651555b9775f5a045ec690b87` | `test: validate numerical overflow handling` | `tests/test_correlation.py` | Prevenção de wraparound e detecção de overflow · 24 casos aprovados | 0 |
| `79d8c8cdf4025ccd47eb0d0c4c49bc0871487c60` | `test: reject invalid correlation inputs` | `tests/test_correlation.py` | Entradas inválidas em ambos os argumentos · 52 casos aprovados | 0 |
| `79f06ad9ae58f8cae3bc29f0c9dd1d4978acc4e4` | `test: verify Sobel examples from course slides` | `tests/test_correlation.py` | Cinco vizinhanças dos slides · 57 casos aprovados | 0 |
| `712496813a648b9c812079a9161a1546142cfc7d` | `test: evaluate correlation on official images` | `tests/correlation_experiments.py` | 14 ensaios completos, reabertura das respostas e compilação | 0 |
| `0a31f1db0fc64f8c5235e76dd30c6a32f5630042` | `docs: record correlation validation and benchmark results` | `docs/development_reports/03_correlation_tests.md` | Relatório de cálculos, evidências observadas e defesa | 0 |
| `b28352fbcf1a05cb51d207df52e05d591ae371a8` | `docs: record evidence for correlation requirements` | `docs/requirements.md` | Rastreabilidade dos quatro requisitos atendidos | 0 |
| `98791ca2e1079e334e850e05b38c0bcbf655ca01` | `docs: mark correlation validation stage complete` | `docs/implementation_plan.md` | Atualização do estado e dos entregáveis da Etapa 3 | 0 |
| `aee9ce56d0c29bf834d2c0060a907d3173a14063` | `docs: record executed correlation validation coverage` | `docs/validation_plan.md` | Cobertura executada C01–C13 e casos futuros preservados | 0 |
| `ba26f70c0c4c3533c1eba7dbf3abe600f016d870` | `docs: explain how to reproduce correlation validation` | `README.md` | Comandos de reprodução e localização dos resultados | 0 |

Antes desta consolidação, foram confirmados 17 commits e 17 pushes, com
a árvore limpa e `ba26f70c0c4c3533c1eba7dbf3abe600f016d870` como ponta local
e remota. `git diff --check 0d8060d..HEAD` retornou 0. O hash desta
consolidação e a confirmação de seu push são registrados no encerramento.
