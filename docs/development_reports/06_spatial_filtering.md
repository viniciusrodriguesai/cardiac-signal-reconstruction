# Etapa 6 — Filtragem espacial dos traçados cardíacos

Introdução ao Processamento Digital de Imagens, UFPB, 2026.2. Professor Leonardo.
Sessão de 26/11/2026. A Etapa 6 aplica e avalia Gaussiano e Sobel nos três
traçados limpos da Figure1.png. Os resultados mantêm o alinhamento espacial,
a máscara binária e a régua original de cada painel.

## 1. Escopo, fontes e referência inicial

R08 rastreia o Requisito 2, item 3, da especificação oficial, p. 1. Ele exige
usar a correlação espacial do Requisito 1 para filtrar os traçados. Gaussiano
e Sobel são exemplos na especificação e ambos foram solicitados nesta etapa.
A descrição dos algoritmos e a produção de intermediários fornecem
evidências de R14 e R15, que também abrangem a entrega acadêmica.

| Material consultado | Aplicação |
|---|---|
| `Especificacao_do_Trabalho_Pratico.pdf`, pp. 1–2 | Requisitos oficiais de aplicação, operador próprio e documentação. |
| `PDI2026.2.pdf`, pp. 201–205 | Suavização, pesos com soma unitária, distribuição gaussiana bidimensional e exemplos. |
| `PDI2026.2.pdf`, pp. 223–230 | Normas do gradiente, matrizes Sobel, sinais nas vizinhanças e interpretação de bordas. |
| Relatórios das Etapas 1–5, requisitos e planos | Inventário, contrato de correlação, validação prévia, caixas das ROIs, máscara de traçado e réguas. |
| Intermediários locais de pré-processamento | Comparativo original/limpo, máscaras e metadados das ROIs. |

As páginas são físicas, numeradas a partir de 1. O texto foi extraído com
`pdftotext` e a especificação e os 13 slides foram conferidos em renderizações
do `pdftoppm`. Os avisos de fontes Symbol e ArialUnicode do Poppler motivaram
a conferência visual das fórmulas e matrizes nas páginas renderizadas.
A documentação das etapas anteriores registra a proveniência dos arquivos.
Os sete materiais do inventário local conferiram em tamanho e SHA-256.
A Figure1.png oficial tem 707 × 867 pixels, é RGB, ocupa 134.713 bytes e tem hash
`46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b`.

A sessão começou com 91 commits e `main` local e remota em
`9ce63889708ae40c593b77ddbf8f63553f2fda3d`. O GitHub retornou `PRIVATE`.
A suíte de referência aprovou 103 testes em 0,95 s.

## 2. Fundamentos e exemplos manuais

### Correlação espacial do grupo

Com uma máscara de altura $m$ e largura $n$, a âncora tem linha
$a=\lfloor m/2\rfloor$ e coluna $b=\lfloor n/2\rfloor$. A imagem estendida
$I_0$ vale zero fora da ROI, e a função devolve um valor para cada pixel da ROI.

$$
R_h[i,j]=\sum_{u=0}^{m-1}\sum_{v=0}^{n-1} h[u,v]\, I_0[i+u-a,j+v-b].
$$

O requisito acadêmico vincula diretamente os filtros a esse cálculo de
vizinhança. Usar `src.correlation.correlate2d` aplica os mesmos laços de
multiplicação e soma já validados nas Etapas 2 e 3, com a mesma âncora, a
mesma ordem dos coeficientes, o mesmo zero padding e produtos e somas em
`float64`. Isso permite reproduzir uma resposta com uma janela e uma
máscara escritas no papel. A correlação entrega a soma de produtos. Uma
inversão dos coeficientes nos dois eixos deixaria a Gaussiana simétrica
igual, mas inverteria os sinais de Sobel.

### Gaussiana discreta

A distribuição gaussiana isotrópica centrada na origem, para deslocamentos
$(x,y)$ em pixels e desvio padrão $\sigma>0$, é

$$
G(x,y)=\frac{1}{2\pi\sigma^2}\exp\left(-\frac{x^2+y^2}{2\sigma^2}\right).
$$

Para construir uma máscara finita, amostram-se deslocamentos inteiros em
torno de sua âncora. Seja $w(x,y)=\exp(-(x^2+y^2)/(2\sigma^2))$ e $S$ a
soma dos pesos amostrados. O prefator $1/(2\pi\sigma^2)$ é comum a todos os
termos e cancela ao dividir pela soma discreta. Com $h=w/S$,
$\sum h=(\sum w)/S=1$, à precisão de ponto flutuante. A normalização pertence
à máscara. A correlação recebe os pesos definidos e aplica a fórmula da
seção anterior a todas as janelas, sem divisão por uma norma ou pelo suporte
válido. O tamanho delimita o suporte e o sigma controla a concentração
dos pesos dentro desse suporte.

Para $\sigma=1/\sqrt{2\ln 2}\approx0{,}8493$, os pesos ainda sem
normalização valem 1 no centro, 1/2 nos quatro vizinhos axiais e 1/4 nos
quatro cantos de uma máscara 3 × 3. A soma é 4. O resultado coincide com
o exemplo da p. 202.

```text
h = (1/16) × [[1, 2, 1],
              [2, 4, 2],
              [1, 2, 1]]
```

Em uma imagem constante de nível 16, um interior com suporte completo
responde 16. Ao centrar a janela sobre uma borda reta, os pesos válidos
perfazem 12/16 e a resposta vale 12. No canto, sobram 9/16 e a saída vale
9. Para um impulso unitário distante da margem, a saída tem os mesmos
pesos em torno do impulso por simetria.

### Sobel

Na imagem, $x$ cresce para a direita e $y$ para baixo. Usa-se a notação
$G_x$ para a derivada na direção horizontal e $G_y$ para a vertical. As
páginas 227–228 nomeiam as máscaras pela orientação da borda detectada.

```text
Sobel vertical, Hx       Sobel horizontal, Hy
  [-1, 0, 1]              [-1, -2, -1]
  [-2, 0, 2]              [ 0,  0,  0]
  [-1, 0, 1]              [ 1,  2,  1]
```

As máscaras combinam a diferença $[-1,0,1]$ no eixo de derivação e os
pesos $[1,2,1]$ no outro eixo. A soma nula rejeita uma constante no
interior. $G_x>0$ significa aumento para a direita e $G_y>0$ aumento para
baixo. Valores negativos indicam a transição inversa. Sem reescalonar os
pesos, uma rampa $I(x,y)=3x-4y$ produz $G_x=8\cdot 3=24$ e
$G_y=8\cdot(-4)=-32$ no interior. A magnitude vale
$\sqrt{24^2+(-32)^2}=40$.

$$
M=\sqrt{G_x^2+G_y^2},\qquad \theta=\operatorname{atan2}(G_y,G_x).
$$

`np.hypot` calcula a norma euclidiana. A p. 223 apresenta também a norma L1,
usada no exemplo da p. 229. Na vizinhança
`[[10,10,10],[0,10,10],[0,0,10]]`, obtém-se $(30,-30)$, com L1 de 60
e magnitude euclidiana de $30\sqrt 2$. Aqui a orientação é $-\pi/4$
em coordenadas da imagem, com positivos no sentido horário. O exemplo em
coordenadas cartesianas dos slides indica $+45^\circ$ para a direção
para cima e à direita. Quando $M=0$, a orientação é indefinida e fica
em `NaN`. Uma linha horizontal clara pode gerar dois extremos com sinais
opostos em $G_y$ e magnitude zero entre eles. Esses extremos localizam
transições nas bordas, e a linha original continua disponível na máscara.

## 3. Implementação e procedimento

`gaussian_kernel(size, sigma)` aceita um inteiro para máscara quadrada ou
uma tupla de dois inteiros para altura e largura. Cada dimensão deve ser
ímpar e positiva. Sigma precisa ser real, positivo e finito em `float64`.
A função escala os deslocamentos antes de elevá-los ao quadrado para
manter o peso central igual a 1 mesmo quando sigma é muito pequeno. Quando
os pesos distantes ficam abaixo da faixa representável, arredondam para
zero. Em sigma muito grande, os pesos tendem à distribuição uniforme na
janela fixa. `gaussian_filter` aplica os pesos em uma chamada à correlação.
`sobel_filter` aplica as duas máscaras `SOBEL_X` e `SOBEL_Y` em chamadas
separadas e retorna as quatro respostas `float64` em `SobelResult`. Ambas
as funções preservam a entrada e a forma $H\times W$.

```text
verificar o SHA-256 da Figure1 e abrir o RGB
segmentar os três painéis e obter a máscara limpa booleana de cada ROI
guardar a máscara original, as caixas e a régua RGB
aplicar correlate2d com Hx e Hy à máscara original
calcular magnitude e orientação a partir de Gx e Gy
para cada tamanho e sigma:
    amostrar a Gaussiana 2D e dividir pela soma dos pesos
    aplicar correlate2d à máscara original com esses pesos
    aplicar Sobel ao mapa gaussiano com duas chamadas à correlação
    comparar as respostas e a ocupação 2D em níveis fixos de diagnóstico
    guardar as respostas brutas, os tempos e as visualizações alinhadas
```

Os filtros recebem uma ROI inteira, com curva igual a 1 e fundo igual a 0.
Os recortes diagnósticos são feitos depois da filtragem. O filtro 3 × 3
usa um pixel de extensão em cada lado, o 5 × 5 usa dois e Sobel usa um.
No encadeamento, cada chamada estende por zeros a sua própria entrada.
O espaço de influência pode alcançar duas ou três linhas e colunas a
partir da borda da ROI, conforme a máscara Gaussiana. Uma diferença
calculada na margem pode refletir a fronteira com o exterior. A caixa
da plotagem permanece registrada dentro da ROI. O custo espacial direto
de uma aplicação é `O(HWmn)` e a forma de cada resposta continua a da ROI.

As alternativas executadas foram Gaussiano 3 × 3 com sigma de 0,55 e 0,80 px,
5 × 5 com sigma de 0,80 e 1,10 px, Sobel direto e Sobel aplicado a cada saída
gaussiana. Usar sigma de 0,80 px nas duas dimensões permite comparar o efeito
do suporte mantendo o desvio padrão. O Gaussiano antes do Sobel permite
observar quanto a média atenua transições de alta frequência espacial.

## 4. Método de comparação e resultados gerais

O executor `tests/filtering_experiments.py` parte da Figure1.png íntegra
e chama a segmentação e o pré-processamento das etapas anteriores. Cada
filtro recebe a máscara integral da ROI. OpenCV só auxilia a contagem de
componentes de oito vizinhos no experimento e a segmentação e limpeza
existentes. O NumPy constrói as máscaras, calcula magnitude e orientação
e guarda os arrays. O Pillow lê a figura e grava as prévias. A aplicação
espacial ocorre em `correlate2d` para todos os ensaios.

| Máscara gaussiana | Sigma (px) | Peso central | Peso do vizinho axial a 1 px | Peso do canto |
|---|---:|---:|---:|---:|
| 3 × 3 | 0,55 | 0,522831 | 0,100120 | 0,019172 |
| 3 × 3 | 0,80 | 0,272496 | 0,124758 | 0,057118 |
| 5 × 5 | 0,80 | 0,249117 | 0,114054 | 0,000481 |
| 5 × 5 | 1,10 | 0,136565 | 0,090339 | 0,005008 |

Compararam-se os mapas em escala fixa e os suportes 2D em três níveis
de diagnóstico, 0,25, 0,50 e 0,75. Um pixel original abaixo do nível e
um pixel de fundo que o atingiu são contados separadamente. Uma
separação horizontal curta tem 1–3 pixels de fundo entre dois pixels
consecutivos do traçado na mesma linha da máscara original. Conta-se seu
preenchimento quando o intervalo e os dois extremos atingem o nível.
A definição vertical troca linhas por colunas.
Isso mede a fusão local entre trechos próximos. A mediana de pixels por
coluna ocupada mede densidade vertical, que inclui traços íngremes e
trechos sobrepostos. Ela serve como indício de espessamento, sem estimar
espessura de pincel. As janelas da linha de base, dos transientes e da área
densa têm suas caixas registradas no JSON.

| Entrada limpa | Dimensão (altura × largura) | Pixels de traçado | Colunas ocupadas | Mediana de pixels/coluna ocupada | Extremos em y local |
|---|---:|---:|---:|---:|---:|
| Normal | 243 × 691 | 7.511 | 668 | 5 | 6–199 |
| Still | 228 × 691 | 6.276 | 666 | 5 | 59–165 |
| VSD | 228 × 691 | 19.083 | 668 | 19 | 13–198 |

Cada célula da próxima tabela registra pixels originais abaixo do nível,
pixels de fundo que atingiram o nível e separações horizontais preenchidas,
nessa ordem. Todos os números usam a ROI integral e o nível 0,50.

| Gaussiana | Normal | Still | VSD |
|---|---:|---:|---:|
| 3 × 3, σ = 0,55 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| 3 × 3, σ = 0,80 | 0 / 36 / 36 | 0 / 42 / 42 | 2 / 98 / 97 |
| 5 × 5, σ = 0,80 | 5 / 212 / 212 | 6 / 128 / 128 | 13 / 739 / 737 |
| 5 × 5, σ = 1,10 | 53 / 291 / 243 | 59 / 201 / 162 | 147 / 958 / 872 |

A 0,50, todas as combinações mantiveram um componente de oito vizinhos
e nenhuma coluna vazia interna. Só Normal perdeu uma coluna de ponta
no 5 × 5 com σ = 1,10 px, passando de 668 a 667. A conectividade global
oculta as alterações no interior do traçado. Para a Gaussiana mais leve,
o centro vale 0,522831 e os demais pesos juntos somam 0,477169. Em uma
máscara binária, um pixel que vale 1 contribui por si só mais de 0,50 e
um pixel que vale 0 recebe no máximo 0,477169. Assim, o suporte a 0,50
é idêntico por construção nos três painéis. A resposta contínua ainda
atenua estruturas finas e espalha parte da intensidade aos vizinhos.

| Sensibilidade na ROI integral | Normal | Still | VSD |
|---|---:|---:|---:|
| Fundo que atingiu 0,25, 3 × 3, σ = 0,55 | 281 | 194 | 930 |
| Fundo que atingiu 0,25, 5 × 5, σ = 1,10 | 2.671 | 2.341 | 5.230 |
| Traçado abaixo de 0,75, 3 × 3, σ = 0,55 | 59 | 70 | 166 |
| Traçado abaixo de 0,75, 5 × 5, σ = 1,10 | 2.518 | 2.274 | 4.623 |

Nenhum pixel original ficou abaixo de 0,25 em qualquer combinação. A
0,75, os dois filtros 5 × 5 reduziram em um pixel cada extremidade
vertical da caixa total dos três sinais. No conjunto de Gaussiana e
limiar, a regularização altera quais pixels ainda representam os picos.
Os limiares descrevem esse efeito e ficam restritos ao diagnóstico.

### Normal

Os transientes S1 e S2 e a linha de base ondulada ficaram visíveis na
máscara limpa e no mapa gaussiano leve. A 0,50, o 3 × 3 com σ = 0,55
manteve os extremos nas janelas S1 (y = 27–172) e S2 (y = 6–199), a
ocupação e os espaços entre os ramos. Com o 5 × 5 de σ = 1,10, 13 pixels
originais em S1 e 9 em S2 ficaram abaixo do nível. Preencheram-se 106 e
100 separações horizontais curtas nessas janelas. A inspeção ampliada
mostra faixas negras estreitas fechadas entre ramos dos transientes,
embora os extremos verticais continuem no mesmo y a 0,50. Na linha de
base, a mesma configuração deixou 4 pixels originais abaixo de 0,50
e acrescentou 9 de fundo. A borda da linha de base é destacada em
`Gy`, enquanto as transições verticais dos transientes aparecem com
sinais opostos em `Gx`. A magnitude mostra contornos duplos.

### Still

Os picos e vales globais em y = 59–165 permanecem a 0,50 em todas as
alternativas, mas a linha de base perdeu sua linha extrema superior na
janela observada com as duas máscaras 5 × 5. Na região SM, o amplo
5 × 5 de σ = 1,10 acrescentou 50 pixels e deixou 13 originais abaixo
de 0,50. Preencheu 44 das 105 separações horizontais curtas da janela. A
mediana de pixels por coluna ocupada no SM foi de 15 para 16 com as duas
máscaras 5 × 5. O 3 × 3 de σ = 0,80 já preencheu 12 separações curtas do
SM e sua única separação vertical contabilizada. O 3 × 3 de σ = 0,55
mantém os espaços entre as oscilações a 0,50. Em 0,75, 13 pixels
originais do próprio SM ficam abaixo do nível mesmo com esse filtro leve.
A sequência de oscilações deve ser lida prioritariamente na máscara.

### VSD

Na janela densa, o 5 × 5 de σ = 1,10 deixou 69 pixels originais abaixo
de 0,50, acrescentou 627 e preencheu 584 das 972 separações horizontais
curtas e 4 das 4 verticais. Na janela dos extremos, 261 das 402 separações
horizontais curtas foram preenchidas e a mediana de pixels por coluna
passou de 69 para 77. O contorno mostra ramos de oscilações próximas
fundidos, especialmente no intervalo dos picos mais altos do centro.
O 5 × 5 de σ = 0,80 também une estruturas. Na janela densa, preencheu
505 separações horizontais curtas. O 3 × 3 de σ = 0,80 começou a alterar
o suporte nesse trecho, com 50 separações horizontais curtas preenchidas
e 2 pixels originais abaixo de 0,50.

A 0,50, os extremos globais y = 13 e y = 198 permaneceram, assim como
as 668 colunas ocupadas. Na variante 5 × 5 de σ = 1,10, apenas dois
dos três pixels originais em y = 13 e dois dos quatro em y = 198
atingiram 0,50. Assim, manter a altura global coexistiu com mudança
de suporte horizontal nas pontas. Em 0,75, os extremos deslocaram-se
para y = 14 e y = 197, e a extensão vertical de 185 para 183 px.
A menor intensidade de um pixel original da janela densa desceu de
0,642 no Gaussiano leve para 0,352 no mais amplo. A atenuação é de
intensidade de imagem. O raster observado permite medir deslocamento
em pixels e fusão de suporte, sem inferir a amplitude acústica ou
contar ciclos cardíacos perdidos a partir de trechos fundidos. Foram
descartadas as duas configurações 5 × 5 como representação principal
do VSD. O Sobel direto continua disponível para comparar os flancos.

### Respostas Sobel, margens e ruído residual

No Sobel direto, os intervalos de `Gx` e `Gy` foram de −4 a 4 e a
magnitude variou de 0 a 4,472 em todos os painéis. Os máximos da magnitude
após o Gaussiano foram de 3,752, 3,257, 3,097 e 2,571, na ordem da tabela
de máscaras. O Gaussiano de maior suporte suaviza bordas e reduz o
contraste de detalhes. Na base, a resposta dupla de `Gy` acompanha a
faixa de traçado. Em trechos quase verticais, a polaridade de `Gx` ajuda
a ver os flancos. Em VSD, a menor separação faz as respostas de flancos
próximos se sobreporem. As linhas de base têm pequenas oscilações na
entrada limpa. No sintético foi possível provar a atenuação de ruído
isolado, mas nos painéis oficiais falta uma referência que separe
pequenas oscilações verdadeiras, antialiasing residual e ruído.

A faixa externa de um pixel das três ROIs estava sem traçado. O Sobel
direto teve quatro respostas de magnitude não nula nessa faixa no
Normal, com máximo de 3,162. Still e VSD deram zero. O último pixel
de traçado no Normal está na penúltima coluna, e sua vizinhança alcança
a primeira coluna fora da ROI ao calcular a saída na margem. Com
Gaussiano seguido de Sobel, há respostas nas faixas de dois e de três
pixels dos três painéis. Essa medição indica proximidade da fronteira.
A influência de dados externos desconhecidos foi isolada no teste de
imagem constante, em que o zero padding produz resposta de borda.
A soma da resposta gaussiana em Normal caiu de 7.511 para 7.510,858
com a variante mais ampla. Parte do peso centrado perto da direita
alcança pontos fora da saída. Still e VSD conservaram a soma nessa
precisão. Manter a ROI inteira reduz o efeito de aplicar padding
junto aos limites das janelas diagnósticas.

A máscara de ambiguidade da Etapa 5 ficou vazia nos três painéis sob
seu critério. Isso é compatível com os ramos muito próximos do VSD
que os ensaios de suporte evidenciaram. As caixas densas permanecem
indicadas no JSON para que a revisão use o raster e as respostas
coordenadas. Uma coluna ocupada pode conter diversos candidatos,
especialmente quando os traçados oscilam em poucos pixels horizontais.

## 5. Tempos, testes e verificação dos arquivos

Medições em Windows, Intel Core i5-1235U, Python 3.11.0, NumPy 2.2.6,
OpenCV 4.12.0.88 e Pillow 12.0.0. Pytest 8.4.2 foi usado na validação.
Cada operação teve uma chamada de aquecimento e três chamadas medidas
com `perf_counter` sobre a ROI já em memória. A medida gaussiana
inclui construir a máscara. A medida Sobel inclui ambas as correlações,
magnitude e orientação. Leitura, segmentação, limpeza, métricas e gravação
ficam fora do cronômetro.

| Operação | Normal, med. (s) | Still, med. (s) | VSD, med. (s) |
|---|---:|---:|---:|
| Sobel direto | 2,153 | 2,967 | 3,235 |
| Gaussiano 3 × 3, σ = 0,55 | 1,707 | 1,228 | 1,668 |
| Sobel após 3 × 3, σ = 0,55 | 3,309 | 3,442 | 5,081 |
| Gaussiano 3 × 3, σ = 0,80 | 1,721 | 1,387 | 1,838 |
| Sobel após 3 × 3, σ = 0,80 | 2,776 | 2,887 | 3,310 |
| Gaussiano 5 × 5, σ = 0,80 | 4,202 | 3,285 | 3,927 |
| Sobel após 5 × 5, σ = 0,80 | 3,508 | 2,868 | 3,582 |
| Gaussiano 5 × 5, σ = 1,10 | 4,475 | 4,119 | 3,999 |
| Sobel após 5 × 5, σ = 1,10 | 2,655 | 3,318 | 3,153 |

As amostras de Sobel direto do Normal variaram de 0,850 a 3,401 s.
O JSON registra as três amostras de cada linha, mínimo, mediana e máximo
em milissegundos. A variação limita comparações finas de desempenho
entre painéis. O maior custo da Gaussiana 5 × 5 é compatível com 25
produtos por pixel, frente aos 9 da máscara 3 × 3. O custo dos dois
gradientes se mantém em duas correlações 3 × 3 por operação.

| Grupo em `tests/test_filtering.py` | Casos | Verificação efetiva |
|---|---:|---|
| Gaussiana | 32 | Máscara literal da aula, soma, simetria, forma retangular, validação de dimensões e sigma, extremos de float64, impulso, constante incluindo os quatro cantos e rampa. |
| Sobel | 7 | Degraus nos dois eixos e nos dois sentidos, rampa com magnitude 40 e ângulo conhecido, exemplo diagonal e constante com bordas assinadas. |
| Contrato e integração | 2 | Identidade com o operador do grupo, chamadas observadas e máscaras recebidas, entradas somente leitura, formas, memória independente e repetição exata. |
| Estruturas conhecidas | 2 | Ponto isolado atenuado no mapa contínuo, pico e vale preservados a 0,50, flancos assinados de linha fina e fusão de duas faixas separadas com Gaussiana ampla. |
| Painéis oficiais | 3 | Normal, Still e VSD com Gaussiano, Sobel direto e encadeado e verificação local independente em 12 pontos de controle. Máscara e régua preservadas. |

No teste de delegação, o operador monitorado registra a imagem e a máscara
recebidas. Retornos conhecidos 0,75, 3 e 4 são usados para demonstrar
que a saída gaussiana recebe 0,75 e o Sobel usa 3 e 4, gerando magnitude 5.
Os demais testes usam o operador real. No oficial, as nove posições
da janela são lidas e as fórmulas escalares calculadas diretamente
para confrontar os resultados em doze controles. Não houve falhas nem
resultados ignorados durante a validação.

| Execução com Python da `.venv` | Aprovados | Falhas | Ignorados | Tempo Pytest |
|---|---:|---:|---:|---:|
| `-m pytest -q`, antes da implementação | 103 | 0 | 0 | 0,95 s |
| `-m pytest -q tests/test_filtering.py` | 46 | 0 | 0 | 16,18 s |
| `-m pytest -v` | 149 | 0 | 0 | 21,85 s |
| `-m pytest -q` | 149 | 0 | 0 | 24,03 s |
| `-m pytest -q --ignore=tests/test_filtering.py` | 103 | 0 | 0 | 1,11 s |

Os 57 casos de correlação, 21 de segmentação e 25 de pré-processamento
voltaram a passar. Também passaram a compilação e o `pip check`.
As chamadas espaciais ficaram restritas à função do grupo. Nenhum
algoritmo anterior precisou de correção.

O experimento gerou 94 arquivos em `outputs/intermediate/filtering/`.
Cada pasta `normal/`, `still/` e `vsd/` contém 31 arquivos.

| Produto local | Conteúdo |
|---|---|
| `trace_mask.npy`, `trace_mask.png`, `clean_rgb.png`, `ambiguous_mask.png` | Máscara booleana de entrada, sua prévia e produtos alinhados da Etapa 5. |
| `time_ruler.png` | Régua RGB original com as marcações temporais. As coordenadas da ROI, da plotagem e da régua estão no JSON. |
| `sobel_direct/response.npz` | Arrays `gx`, `gy`, `magnitude` e `orientation` do Sobel direto, em float64. |
| `gauss_*/response.npz` | Array `gaussian` e os quatro arrays Sobel da entrada suavizada, em float64. |
| `gaussian.png`, `gx.png`, `gy.png`, `magnitude.png` | Prévias fixas em 8 bits. Gaussiano usa escala 0–1, componentes assinadas usam −4 a 4 e magnitude usa 0 a √32. |
| `comparison.png`, `details_at_050.png` | Alternativas alinhadas e ampliação por vizinho mais próximo das janelas em 0,50. |
| `filtering_metadata.json` na raiz das evidências | Inventário de formas, caixas, máscaras, parâmetros, intervalos, níveis diagnósticos, tempos e observações. |

Foram reabertos os 75 PNGs e os 18 arquivos numéricos. A máscara, o RGB
limpo, a máscara de ambiguidade e a régua coincidiram pixel a pixel com a
Etapa 5. Cinco caixas por painel coincidiram com o JSON anterior. Foram
verificados tipo, forma, extremos numéricos, magnitude, posições de
`NaN` e correspondência das prévias PNG às escalas fixas. O JSON
preserva as medições e os dados brutos preservam sinais negativos e a
precisão. Em float64, o máximo gaussiano experimental pode exceder 1
por arredondamento da ordem de 2,2 × 10⁻¹⁶. A prévia limita o intervalo
apenas ao converter para 8 bits.

Durante a inspeção, a fonte padrão do Pillow exibiu incorretamente
os símbolos de tamanho e sigma nas legendas. Foi aplicada a grafia
`3 x 3, sigma 0.55` e os comparativos foram recompostos a partir dos
arrays e PNGs já gravados. As escalas, as medições e os dados brutos
permaneceram os da execução oficial. A comparação visual da nova
renderização confirmou a leitura das legendas.

## 6. Representações para a Etapa 7 e limites

| Sinal | Entrada principal | Informação auxiliar |
|---|---|---|
| Normal | Máscara limpa booleana e caixas, com régua RGB | Gaussiano 3 × 3, σ = 0,55 como mapa suavizado de referência. Usar Sobel direto e após a suavização leve para conferir os flancos de S1/S2. |
| Still | Máscara limpa booleana e caixas, com régua RGB | Sobel direto para revisão de bordas. O Gaussiano 3 × 3, σ = 0,55 pode apoiar inspeção, preservando a máscara como referência na região SM. |
| VSD | Máscara limpa booleana e caixas, com régua RGB | Sobel direto assinado e magnitude para revisar flancos. Comparar Gaussiano leve apenas com a máscara ao lado. Manter as variantes 5 × 5 para demonstrar a fusão observada. |

As réguas continuam em RGB com as mesmas caixas e limites da Etapa 5.
Os valores de intensidade filtrada descrevem vizinhanças da máscara.
As coordenadas das pontas são evidência espacial, e a magnitude Sobel
mede mudanças de intensidade entre pixels. Para inferir forma de onda,
a Etapa 7 precisará tratar colunas com múltiplos candidatos e localizar
referências geométricas na régua em uma atividade própria. A Figure1
possui resolução, espessura e antialiasing finitos. A ausência de uma
curva original densa limita a análise a mudanças observáveis no raster,
aos pontos avaliados e aos oráculos sintéticos.

## 7. Comandos e histórico Git

Na raiz, os comandos abaixo reproduzem a validação e os intermediários.
A verificação de materiais comparou tamanho e SHA-256 dos sete arquivos
com `docs/references/setup_inventory.json`. Foi usada a `.venv` existente.

```powershell
Get-FileHash -Algorithm SHA256 data/raw/Figure1.png
.\.venv\Scripts\python.exe -m tests.filtering_experiments
.\.venv\Scripts\python.exe -m pytest -q tests/test_filtering.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/test_filtering.py
.\.venv\Scripts\python.exe -m compileall -q src tests main.py
.\.venv\Scripts\python.exe -m pip check
git check-ignore -v data/raw/Figure1.png outputs/intermediate/filtering/filtering_metadata.json
git ls-files -- data/raw data/test_images docs/references outputs
git ls-remote origin refs/heads/main
gh repo view --json nameWithOwner,visibility,defaultBranchRef
```

Antes da implementação, foram conferidos status, remotos, branch,
upstream, histórico, total de commits e HEAD remoto. Para cada alteração
da tabela foram executados `git status --short`, `git diff`, leitura
integral se o arquivo era novo, `git add -- <caminho>`, `git diff --cached`,
`git diff --cached --check`, commit, push e `git status`. Cada push
retornou código 0 e alinhou `main` ao upstream. A pasta local de
intermediários e os materiais oficiais foram excluídos pelo
`.gitignore`. O encerramento verifica o commit deste relatório junto
ao HEAD remoto e informa seu hash, evitando autorreferência.

| Hash | Mensagem | Arquivo e justificativa | Código do push |
|---|---|---|---:|
| `0490f745f4e6131efe00244819248bca992524e9` | `docs: define spatial filtering acceptance criteria` | `docs/validation_plan.md` · Definir oráculos, níveis e critérios antes da avaliação. | 0 |
| `404044b6eecda79a4c700d8cd930e4b4be5e4b3e` | `feat: generate normalized discrete Gaussian kernels` | `src/filtering.py` · Gerar pesos isotrópicos, validar parâmetros e normalizar a máscara. | 0 |
| `eb9548689ce5731f7700d0a32c5599d73a2457c2` | `feat: apply Gaussian smoothing through custom correlation` | `src/filtering.py` · Usar o operador do grupo para aplicar a máscara. | 0 |
| `c6daef4f04409d8cb3e77842199adeda33eb40f9` | `feat: compute signed Sobel gradients through custom correlation` | `src/filtering.py` · Implementar componentes, magnitude e orientação em float64. | 0 |
| `94ffca87f41edaeb983728e36d6afec2429356c3` | `test: check Gaussian weights and smoothing against independent oracles` | `tests/test_filtering.py` · Verificar 32 casos de pesos, parâmetros, impulso, constante e rampa. | 0 |
| `8ab4e42831af5d7b79b1ed9dd20ebf6b9a7ff92a` | `test: validate Sobel responses on steps ramps and borders` | `tests/test_filtering.py` · Verificar sete casos de derivadas, magnitude e bordas. | 0 |
| `d00027aa41441dca8b7e8a81abbed14a97071b41` | `test: verify filter delegation and repeatability` | `tests/test_filtering.py` · Conferir delegação, integridade e repetibilidade. | 0 |
| `f1b752b1b017a813a766300a920d7cd6c6659c66` | `test: contrast waveform preservation and gap bridging on synthetic rasters` | `tests/test_filtering.py` · Validar preservação e fusão de estruturas conhecidas. | 0 |
| `e76ed4e12678a8f4f27993dfa999c95b9a9c5540` | `test: process all official waveform panels with spatial filters` | `tests/test_filtering.py` · Verificar os três painéis e 12 controles com oráculos locais. | 0 |
| `aa7a5d5e3c3ae73d8e30c19cb7253e3338b45616` | `docs: explain Gaussian and Sobel filtering foundations` | `docs/development_reports/06_spatial_filtering.md` · Registrar fontes, fórmulas, exemplos manuais e procedimento. | 0 |
| `391cea740023474eb910bdc7a872bc91abd0bd4c` | `docs: explain how to reproduce spatial filtering experiments` | `README.md` · Incluir comandos e formatos para reprodução. | 0 |
| `838358f84a994d51a80cd8215f60fa1c4775e924` | `feat: export aligned spatial filtering experiments for the official panels` | `tests/filtering_experiments.py` · Gerar os intermediários e as medidas dos três painéis. | 0 |
| `0d62898158284a741ba1fe87a1de07efc3a75f96` | `docs: record R08 verification and filtering evidence` | `docs/requirements.md` · Registrar R08 e as evidências de R14 e R15. | 0 |
| `21a53d7c0ae81b49a1ab0ecc11e638bb87cf5142` | `docs: mark spatial filtering complete and record stage seven inputs` | `docs/implementation_plan.md` · Documentar o encerramento técnico e os insumos da próxima etapa. | 0 |
| `9224b2b1840ac47b4672b5ba53a71a2c30af0cde` | `docs: record executed spatial filtering validation` | `docs/validation_plan.md` · Registrar V06 e os resultados executados. | 0 |
| `41d48d8f404e02529015380dbd532f5a0bb4f315` | `docs: update project status after verifying spatial filtering` | `README.md` · Atualizar o estado da suíte e do projeto. | 0 |

## 8. Perguntas para apresentação

| Pergunta | Resposta |
|---|---|
| Por que usar a correlação do grupo? | É a exigência do item 3. A rotina usa os pesos recebidos na mesma ordem, desloca a janela no domínio espacial, multiplica e soma com zero padding. Os testes da Etapa 6 observam as três chamadas e as máscaras recebidas. |
| O que se normaliza na Gaussiana? | Os pesos amostrados são divididos por sua soma, de modo que uma constante interna seja preservada. O operador continua produzindo a soma de produtos. |
| O que muda ao aumentar sigma ou a dimensão? | Sigma redistribui o peso dentro da janela. A dimensão altera os deslocamentos disponíveis. A σ = 0,80, a máscara 5 × 5 preencheu mais separações que a 3 × 3 nos três painéis. |
| Qual Sobel reage a uma borda vertical? | Hx. Ele calcula a derivada na direção horizontal. Hy reage a bordas horizontais. Os sinais correspondem à intensidade em relação às direções direita e abaixo. |
| Por que o exemplo da aula dá 60 para (30, −30)? | O exemplo soma valores absolutos. A implementação usa a magnitude euclidiana de 42,426 e explicita o ângulo em coordenadas da imagem. |
| Por que o Sobel dá dois contornos? | Ao atravessar um traço claro, há uma transição do fundo para o traço e outra do traço para o fundo. Os gradientes têm sinais opostos e a magnitude é positiva nos dois flancos. |
| O que o padding muda na resposta? | Parte da janela cai no exterior zero. Uma constante positiva perde contribuições no Gaussiano e pode adquirir gradiente perto da margem em Sobel. |
| Por que preservar o VSD sem usar suavização ampla como entrada principal? | O 5 × 5 uniu muitos espaços entre ramos dentro de uma única estrutura já conectada. A largura coberta permaneceu inteira, mas os candidatos dentro das colunas mudaram. |
| Qual a diferença entre um PNG e um NPZ? | O PNG mapeia um intervalo fixo para 8 bits para mostrar a resposta. O NPZ guarda as intensidades, sinais, ângulos e `NaN` matemáticos em float64. |
| O que se pode afirmar sobre amplitude? | É possível medir alterações de intensidade de filtro e de posição em pixels. A trajetória unidimensional e a calibração temporal serão tratadas em etapa autorizada. |

## 9. Conclusão

R08 foi demonstrado com a aplicação real dos filtros espaciais às três
ROIs oficiais. As evidências de R14 e R15 ficam disponíveis para a
consolidação acadêmica. A próxima etapa tem acesso às máscaras originais
e ao contexto temporal preservado, além das respostas registradas para
inspeção de bordas e suavização.
