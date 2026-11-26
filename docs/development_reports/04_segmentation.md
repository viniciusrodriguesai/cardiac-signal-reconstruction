# Etapa 4 — Segmentação automática das regiões de interesse

**Data:** 26/11/2026. **Disciplina:** Introdução ao Processamento Digital de
Imagens, UFPB 2026.2. **Professor:** Leonardo.

## 1. Objetivo, fontes e escopo

Isolar automaticamente os três painéis da Figure1.png, conservar seu conteúdo
RGB e manter a origem de cada recorte para o trabalho posterior com o tempo.
O requisito R05 vem do Requisito 2, item 1, da p. 1 da especificação. A
preservação da régua serve à futura execução de R09. A limpeza da grade, dos
eixos e dos textos, a filtragem, a extração do traçado, a calibração e o áudio
pertencem às etapas seguintes. A autorização explícita da Etapa 4 prevaleceu
sobre a frase histórica do AGENTS.md que limitava a Etapa 1.

| Fonte local consultada | Uso |
|---|---|
| `docs/references/Especificacao_do_Trabalho_Pratico.pdf`, pp. 1–2 | Conferência do enunciado com `pdftotext -layout`; sequência obrigatória do pipeline. |
| `data/raw/Figure1.png` e artigo de Tomas et al. já identificado em `docs/requirements.md` | Figura original, ordem visual (a), (b), (c) e contexto da aquisição. |
| `docs/references/PDI2026.2.pdf`, páginas físicas 18, 71, 78, 179, 185, 191–199 e 218 | Segmentação como operação de PDI e exemplos, limiarização pontual, noção de vizinhança, processamento local e adjacência. As passagens de vizinhança apoiam a definição de conectividade; a rotulagem em oito vizinhos é uma escolha desta etapa. |
| AGENTS.md, planos e relatórios 01–03 | Regras de escopo e Git, requisitos, hash do anexo, estado do código e evidências dos 57 testes e dos 14 ensaios anteriores. |

A figura é um PNG RGB de 8 bits por canal, 707 × 867 pixels, 612.969 pixels e
134.713 bytes. O arquivo fornecido representa a figura ampliada em 200% segundo
o enunciado. O arquivo PNG não declara DPI em seus metadados, portanto a medida
usada é a resolução em pixels. O SHA-256 conferido na preparação e após os
ensaios foi `46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b`.

## 2. Leitura da imagem

Os painéis ficam empilhados em uma coluna. Normal é o superior e tem 15 linhas
a mais que os outros dois. Os painéis têm 691 colunas e quase se alinham nas
laterais. Entre o fim exclusivo de um painel e o início do seguinte há 28 e
27 linhas, com margem branca e os rótulos (a) e (b). O rótulo (c) e a legenda
geral ficam abaixo de VSD. Há pequenos fragmentos de texto junto à borda
superior da figura.

O interior é predominantemente branco. Há faixas claras cinza à esquerda e
embaixo, linhas de grade cinza, eixo vertical com percentuais e régua inferior
com segundos. A projeção por coluna mostra o intervalo regular da grade, cerca
de 66–67 pixels. Os grupos de linhas horizontais de grade têm passo próximo
de 28–29 pixels em Normal e 26–27 nos outros painéis. O zero coincide com a
região central dos traçados. A borda superior de VSD é descontínua, com
terminações de linhas verticais, e a borda direita apresenta matiz própria.

As curvas são azuis. Normal mostra dois grupos destacados, Still tem
oscilações entre S1 e S2 e VSD ocupa uma faixa vertical maior, com oscilações
densas e picos próximos ao meio. S1, S2, systole, SM e VSD também têm azul.
Os textos da régua e da anotação de modo têm tons escuros. A máscara azul
também responde a franjas cromáticas da legenda externa.

| Observação quantitativa | Valor |
|---|---:|
| Combinações RGB distintas | 5.837 |
| Branco exato (255, 255, 255) | 448.427 pixels, 73,16% |
| Cinza (240, 240, 240) | 25.337 pixels |
| Extremos observados dos canais | 0 e 255 |
| Média RGB abaixo de 160 | 18.045 pixels |
| Máscara estrutural adotada | 127.179 pixels |
| Máscara de excesso de azul | 27.318 pixels |
| Máximo da projeção por linha, neutros / azul | 691 / 459 pixels |
| Máximo da projeção por coluna, neutros / azul | 701 / 202 pixels |

O histograma RGB local mostra a forte concentração em 255 e o pico em
240. A escala logarítmica permite ver também as intensidades menos frequentes.
As projeções mostram picos verticais da grade e, por linha, picos estreitos da
grade, picos do traçado perto do zero e patamares largos na régua inferior.

## 3. Fundamentos e investigação

Segmentar é atribuir ou agrupar pixels de acordo com características de
interesse. Aqui a ROI é a caixa de um painel completo. Ela inclui a área de
plotagem, que é a área interna onde a curva entra em coordenadas cartesianas,
e as faixas das escalas. As bordas da ROI descrevem o painel. Para calibrar o
tempo serão necessárias as posições das marcas impressas dentro dele.

Para intensidade comparou-se a média $I=(R+G+B)/3$ com 160 e também
a distância ao branco via $\min(R,G,B)<248$. Para a estrutura final, em cada
pixel com máximo $M$ e mínimo $m$ entre os canais, definiram-se duas máscaras
binárias.

$$
N(y,x) = [M < 255]\,[M-m \leq 12],
\qquad A(y,x) = [B-\max(R,G) \geq 22].
$$

Colchetes representam 1 quando a condição é satisfeita e 0 nos demais
pixels. O contraste $M-m$ ajuda a distinguir tons neutros de cores saturadas.
O excesso de azul é calculado em inteiro assinado para preservar diferenças
negativas. Para uma máscara $Q$, as projeções por linha e coluna são
$P_h(y)=\sum_x Q(y,x)$ e $P_v(x)=\sum_y Q(y,x)$. A confirmação de uma
caixa usa apenas a presença por coluna, $\sum_x[\sum_y A(y,x)>0]/w$,
com somas limitadas à caixa.

Dois pixels na máscara estrutural são 8-adjacentes se
$\max(|x_i-x_j|,|y_i-y_j|)=1$. Um componente conexo agrupa pixels ligados
por caminhos de adjacência. A vizinhança de quatro posições usa somente os
vizinhos horizontais e verticais. A de oito também aceita diagonais.
A caixa de um componente toma os menores índices $x_0,y_0$ e os maiores
índices mais um, $x_1,y_1$. A densidade é a contagem de pixels do componente
dividida por $(x_1-x_0)(y_1-y_0)$.

| Ensaio na imagem oficial | Observação, vantagem e decisão |
|---|---|
| Intensidade média < 160, componentes de 8 vizinhos | Realça linhas e textos escuros. Produziu 825 componentes e o maior foi uma borda vertical de apenas 2 × 224. As grades claras não sustentaram os painéis. |
| Quase-branco, mínimo RGB < 248, componentes de 8 vizinhos | Produziu 67 componentes. Os três maiores cobrem os painéis, mas VSD liga-se ao rótulo (b) e começa em y=508. O limiar único aproxima cores demais. |
| Excesso de azul ≥ 22, componentes de 8 vizinhos | Produziu 234 componentes. Os maiores têm caixas 667 × 186 (VSD), 666 × 192 (Normal) e 665 × 106 (Still). Distingue os traçados e textos azuis, porém perde escalas e bordas. A cobertura por coluna é útil para confirmar candidatos. |
| Projeções de pixels e separações por densidade | No ensaio com neutros, média RGB < 245 e dispersão ≤12, um limiar superior à metade da largura produziu 23 intervalos de linhas. A grade fragmenta os picos e VSD não apresenta um primeiro pico na borda superior. A projeção global por coluna identifica a grade, mas mistura painéis. Usar as projeções como diagnóstico e a presença local como evidência. |
| Máscara neutra, conectividade 4 ou 8 | Ambas deram as mesmas três caixas no original. A primeira produziu 1.569 componentes e a segunda 876, sem alterar os limites dos três maiores. Oito vizinhos agregaram mais pixels à estrutura e toleram ligações diagonais. |
| Varredura de limiares do máximo RGB, conectividade 8 | Valores 242, 245, 247, 250, 252 e 254 perderam colunas marginais em VSD. Em 254 o limite direito de VSD era 698, ante 700 para 255. Usou-se 255 para incluir as bordas claras, aceitando sensibilidade ao antialiasing ao redimensionar. Dispersões máximas 8, 12 e 16 mantiveram as três maiores caixas em 255. |

O método final usa a continuidade geométrica da grade, das faixas e das
bordas para delimitar cada painel. A presença azul reduz a chance de aceitar
uma forma cinza sem traçado. A abordagem dispensa reconstruir um retângulo a
partir de picos da projeção e funciona mesmo com a borda superior incompleta
de VSD. Nenhuma máscara espacial foi aplicada. O OpenCV rotula componentes;
a Etapa 4 não precisou chamar a correlação desenvolvida pelo grupo.

## 4. Implementação e decisões

`src/segmentation.py` oferece `segment_graphs(image)`. O argumento é um
`numpy.ndarray` RGB `uint8` de forma `(H, W, 3)`, não vazio. `_masks` calcula
as duas máscaras. `_candidate_boxes` ignora o fundo da rotulagem, aplica os
critérios e ordena as caixas pelo topo. A função pública valida a entrada e
retorna três objetos `GraphROI`, com `signal`, `position`, `bbox`, `image`,
`width` e `height`. A imagem de cada ROI é uma cópia da fatia original.

| Parâmetro | Valor | Justificativa |
|---|---:|---|
| Máximo RGB para nexo estrutural | < 255 | Retém intensidades de borda próximas de branco. |
| Dispersão máxima entre canais | 12 | Mantém tons quase neutros com margem para pequenas diferenças. |
| Excesso de azul | ≥ 22 níveis | Contraste suficiente para evidenciar o azul, inclusive em trechos antialiasados. |
| Conectividade | 8 | Admite ligações de canto. |
| Largura relativa | ≥ 25% da imagem | Exclui fragmentos pequenos com azul próximo e admite margens moderadas. |
| Largura/altura | 1,5 a 6 | Exclui componentes verticalizados e faixas horizontais muito finas. |
| Densidade do componente | ≥ 5% da caixa | Aceita estruturas esparsas, com suporte maior do que alguns pontos extremos. |
| Cobertura por colunas azuis | ≥ 65% | Requer evidência distribuída, tolerando interrupções e as margens internas da escala. |

Os critérios geométricos são dimensionais relativos e foram escolhidos
observando o tamanho dos painéis e dos componentes espúrios, sem usar
extremos absolutos. A função valida a hipótese de exatamente três candidatos.
Uma contagem diferente ou sobreposição dos intervalos verticais gera
`ValueError` com a causa. Forma ou tamanho inválido também gera `ValueError`;
um tipo de objeto ou de pixel incompatível gera `TypeError`.

~~~text
validar imagem RGB uint8
calcular as máscaras neutra e de excesso de azul
rotular os componentes de 8 vizinhos da máscara neutra
para cada componente que não seja fundo
    obter caixa e área
    verificar largura relativa, proporção e densidade
    confirmar a presença de azul em pelo menos 65% das colunas
ordenar caixas candidatas pela borda superior
exigir três caixas com intervalos verticais disjuntos
atribuir normal, still, vsd e copiar os pixels RGB das caixas
~~~

A ordem (a), (b), (c) é a apresentada na legenda oficial. O algoritmo
associa o nome a essa ordem, sem inferência clínica. O canto superior
esquerdo da imagem é (0,0); $x$ cresce à direita e $y$ para baixo. Os fins
são exclusivos. Um pixel da ROI em $(u,v)$ tem posição global
$(x_0+u,y_0+v)$. A cópia usa `image[y0:y1, x0:x1]`.

Para $N=HW$, a limiarização e a rotulagem têm custo de ordem $N$ nesta
implementação, assim como a memória para máscaras, rótulos e estatísticas.
Se $A_i$ são as áreas das caixas que passam nos critérios geométricos e
$k$ é o número de candidatas aceitas, o tempo total é
$O(N+\sum_i A_i + k\log k)$, incluindo a confirmação do azul e a ordenação.
Em um caso aceito, as cópias das três regiões são disjuntas e somam no máximo
$N$ pixels. Antes dessa verificação, a soma de áreas examinadas pode exceder
$N$ quando existem caixas sobrepostas.

## 5. Resultados e avaliação independente

As referências foram anotadas na imagem original pela transição entre o
painel e a margem quase branca, antes da implementação. A anotação inclui a
última linha da franja fina à direita em VSD e exclui os rótulos externos e a
legenda geral. Os valores de referência estão no teste e não são importados
pelo detector. Os critérios foram registrados previamente em
[validation_plan.md](../validation_plan.md).

Se $D$ é a caixa detectada e $R$ a referência, a interseção tem área igual
ao produto das duas extensões de interseção, truncadas em zero. As métricas são
$\mathrm{IoU}=|D\cap R|/(|D|+|R|-|D\cap R|)$,
$\mathrm{cobertura}=|D\cap R|/|R|$ e
$e_i=|D_i-R_i|$ para cada uma das quatro bordas.

| Sinal | Caixa detectada e referência | Largura × altura | Colunas azuis | IoU | Cobertura | Erro por borda |
|---|---|---:|---:|---:|---:|---|
| Normal | (10, 5, 701, 248) | 691 × 243 | 96,38% | 1,000 | 100% | (0, 0, 0, 0) px |
| Still | (10, 276, 701, 504) | 691 × 228 | 96,24% | 1,000 | 100% | (0, 0, 0, 0) px |
| VSD | (9, 531, 700, 759) | 691 × 228 | 96,82% | 1,000 | 100% | (0, 0, 0, 0) px |

Houve três detecções corretas, zero ausentes e zero indevidas na figura
oficial. Os recortes contêm respectivamente 167.913, 157.548 e 157.548
pixels. Foram verificados os quatro limites, a ordem e os pixels das fatias.
Abriu-se a imagem com as caixas e inspecionaram-se visualmente os três PNGs.
As curvas aparecem inteiras, inclusive os picos de S1 e S2, os trechos
periféricos e as oscilações mais densas em VSD. As réguas preservam `seconds`
e as marcações extremas legíveis: Normal 5,665–6,165 s, Still 1,345–1,845 s e
VSD 1,085–1,585 s. Essa leitura visual de 0,500 s em cada painel não executa
R09 e não transforma a largura da ROI em duração.

Em 30 chamadas após uma de aquecimento, sobre a matriz em memória, mediram-se
6,04 ms (mínimo), 7,51 ms (mediana) e 31,48 ms (máximo), com
`time.perf_counter`, Windows e Intel Core i5-1235U. O tempo inclui validação,
máscaras, componentes, seleção e cópias RGB. A leitura do PNG, a geração das
figuras e a gravação ficaram fora da medição. O tempo varia conforme a máquina
e a carga do sistema.

Os nove arquivos verificados estão em `outputs/intermediate/segmentation/`,
diretório local ignorado pelo Git:

| Arquivo | Conteúdo |
|---|---|
| `original_with_detected_rois.png` | Figura com contornos e nomes desenhados em uma cópia. |
| `normal_roi.png`, `still_roi.png`, `vsd_roi.png` | Painéis RGB, reabertos e comparados pixel a pixel com as fatias. |
| `horizontal_projection.png`, `vertical_projection.png` | Contagens por linha e coluna de ambas as máscaras. |
| `segmentation_mask.png` | Máscara diagnóstica com neutros em cinza, excesso de azul em azul e fundo preto. |
| `rgb_histogram.png` | Níveis e frequências por canal com eixo de contagem logarítmico. |
| `segmentation_metadata.json` | Hash e dimensões da entrada, caixas, dimensões, parâmetros, tempo, critérios e limites. |

## 6. Validação, dificuldades e limites

Foram usados Python 3.11.0 no ambiente virtual existente, NumPy 2.2.6,
OpenCV 4.12.0.88, Pillow 12.0.0, Matplotlib 3.10.7 e Pytest 8.4.2, conforme
as dependências já fixadas. O NumPy calcula as máscaras e representa as imagens.
O OpenCV fornece áreas e caixas de componentes. O Pillow controla a leitura
RGB e grava as visualizações. O Matplotlib gera gráficos diagnósticos. Não
foi necessário instalar ou atualizar dependências. `pip check` passou.

~~~powershell
Get-FileHash -Algorithm SHA256 data/raw/Figure1.png
.\.venv\Scripts\python.exe -m pytest -q tests/test_segmentation.py
.\.venv\Scripts\python.exe -m tests.segmentation_experiments
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -q
git check-ignore -v data/raw/Figure1.png outputs/intermediate/segmentation/*
~~~

Na abertura passaram 57 casos em 0,44 s. Com a Etapa 4 foram coletados 78
casos. Passaram 78 em 1,04 s no modo verboso e 78 em 0,69 s no modo conciso,
com zero reprovações e zero ignorados nas duas execuções. Os 57 testes de
correlação passaram e preservam as evidências de R01–R04, em conjunto com os
14 ensaios anteriores da Etapa 3. Os 14 ensaios não foram repetidos.

| Casos da Etapa 4 | Expectativa verificada | Aprovados |
|---|---|---:|
| Caixas sintéticas e chamadas repetidas | Caixas manuscritas exatas, ordem, recortes fiéis, entrada somente leitura intacta, escala preservada e retorno sem memória compartilhada. | 2 |
| Forma e tipo de entrada | Rejeição de eixos vazios, cinza, 1 ou 4 canais, lista, nulo e float32. | 8 |
| Contagem e ordem ambíguas | Sinaliza 0, 1, 2 e 4 painéis e candidatos com sobreposição vertical. | 5 |
| Margens e escala sintéticas | Duas margens assimétricas e ampliação 2× com oráculos geométricos exatos. | 3 |
| Imagem oficial íntegra | Ordem, limites, IoU, cobertura, igualdade das fatias e reprodutibilidade. | 1 |
| Cópias redimensionadas da Figure1.png | Ampliação e redução bilineares de 10% com três caixas e erro ≤7 px frente à referência reescalada. | 2 |

O ensaio sem cor uniu VSD a (b). Na solução adotada a máscara neutra separa
essas estruturas. Limiar estrutural mais alto conservou as franjas no
original. A interpolação em cópias às vezes une fragmentos de texto a Normal:
o maior desvio observado foi de 5 px em 90% e 6 px em 110%, e ainda se
obteve a ordem correta. O original teve erro zero. O teste computa as
escalas a partir das dimensões efetivas do redimensionamento.

A validade se restringe ao leiaute empilhado com contraste e cores similares.
Margens laterais muito grandes podem reduzir a largura relativa para menos de
25%. Mudanças de cor, JPEG, ruído, rotações, uma régua solta do painel ou
grades muito interrompidas podem enfraquecer ou juntar as estruturas. Se
painéis visualmente similares forem trocados, os nomes ainda seguem a ordem
vertical. A concordância de caixas mede localização neste documento; a
fidelidade do traçado rasterizado e do áudio tem outras fontes de erro.

## 7. Preparação para defesa

| Pergunta | Resposta |
|---|---|
| O que é uma ROI? | Um subconjunto escolhido para processamento posterior. Nesta etapa é o painel completo, em um recorte retangular que inclui a régua temporal. |
| Como o algoritmo identifica os gráficos? | Limiariza duas relações entre canais, rotula feições neutras conectadas e busca caixas largas com proporção e densidade adequadas e azul espalhado pelas colunas. |
| Qual técnica foi usada e por quê? | Componentes conexos de oito vizinhos com confirmação cromática. A grade, bordas e faixas retêm a geometria do painel mesmo quando a curva ou o contorno tem descontinuidades. |
| Como os sinais são distinguidos? | A posição vertical estabelece (a) Normal, (b) Still e (c) VSD conforme a especificação. |
| Como comprovar a automação? | Mostrar `segment_graphs` recebendo toda a matriz sem parâmetros de coordenadas e rodar o teste que desloca as caixas por margens diferentes com resultados esperados independentes. |
| Como se calcula a caixa? | Usar os menores índices e adicionar um aos maiores índices do componente. As diferenças produzem largura e altura. |
| Como se verifica que a curva ficou inteira? | Comparar os recortes às fatias RGB e inspecionar picos e extremidades na sobreposição e nos PNGs. A caixa inclui a área interna de plotagem. |
| Como se preserva a informação temporal? | Copiar a régua completa e manter o deslocamento global da ROI. Ler os valores e suas posições caberá à calibração. |
| O que ocorre se mudar a resolução? | Critérios geométricos relativos toleraram as mudanças avaliadas. Limiarização e conectividade podem mudar nos contornos suavizados, como ocorreu perto do topo em cópias bilineares. |
| Quais são as limitações? | O detector pressupõe estrutura neutra conectada, traçado azul, margens e empilhamento semelhantes à figura fornecida. |
| Como foi comprovada a qualidade? | Por três referências independentes, IoU, cobertura, erro por borda, verificação de cópia e inspeção visual. Os sintéticos verificaram perturbações e falhas controladas. |

Na demonstração, mostrar a diferença entre o painel completo e a área interna
de plotagem, acompanhar uma coluna azul da máscara até o critério de cobertura,
explicar a conectividade e converter uma coordenada local para a figura.

## 8. Histórico Git e publicação

A sessão começou em `84b26fe0aeb484cba370a14ed14b2d9f0180f47f`, com
58 commits, `main` limpa e em sincronia com `origin/main`. A privacidade
foi conferida por `gh repo view --json visibility,nameWithOwner`.

Cada alteração passou por `git status --short`, `git diff`, leitura integral
de arquivo novo quando aplicável, `git add -- <arquivo>`, `git diff --cached`,
`git diff --cached --check`, `git commit -m "<mensagem>"`, `git push` e
`git status`. Todos os pushes da tabela retornaram código 0 e mostraram a
atualização de `main`. A auditoria de fechamento inclui `git status`,
`git log --oneline -30`, `git remote -v`, `git branch -vv`,
`git rev-parse HEAD` e `git ls-remote --heads origin`.

| Hash | Mensagem | Arquivo | Alteração e verificação | Código do push |
|---|---|---|---|---:|
| `976032ac397b4e2d926a5987b10bdb368ac007d3` | `docs: define graph segmentation acceptance criteria` | `docs/validation_plan.md` | Fixou métricas e procedimento antes da comparação final. | 0 |
| `5eaa07a986297d07565a4b9c87c71c7f598d4bef` | `feat: detect cardiac graph regions from connected structures` | `src/segmentation.py` | Implementou a detecção. Exemplo no anexo e 57 testes anteriores aprovados. | 0 |
| `6910c80eba8cd7e29e3b13dcdef15b9e713aeb40` | `test: verify synthetic panel geometry and pixel preservation` | `tests/test_segmentation.py` | Dois casos de geometria, preservação e repetição aprovados. | 0 |
| `c87f1c70785c2c85ac2e8ab237cdeb0d89ba6199` | `test: verify segmentation input validation` | `tests/test_segmentation.py` | Adicionou rejeição de entradas inválidas. 10 casos aprovados. | 0 |
| `283adb12eface4fc6b939ef3f670c0c0c76b8393` | `test: reject missing extra and ambiguously ordered panels` | `tests/test_segmentation.py` | Adicionou falhas de contagem e ordem. 15 casos aprovados. | 0 |
| `e2233ec1a8c5a186e0060bfea789a6fb3eca7f5e` | `test: verify segmentation with translated and scaled panels` | `tests/test_segmentation.py` | Adicionou margens e escala sintéticas. 18 casos aprovados. | 0 |
| `d47282f31375f1be94aec0ed84196ae36c104784` | `test: compare official segmentation with independent reference boxes` | `tests/test_segmentation.py` | Adicionou referência da figura íntegra. 19 casos aprovados. | 0 |
| `68e039e9226ba0e35e1ab9989cde53372946bad5` | `test: verify official segmentation after moderate rescaling` | `tests/test_segmentation.py` | Adicionou redimensionamentos da figura. 21 casos aprovados. | 0 |
| `5e606ad981c23ccc9aed49e3c4a9fc30c9e6998d` | `test: export local segmentation evidence and benchmark` | `tests/segmentation_experiments.py` | Executou o benchmark e verificou a criação dos seis arquivos iniciais. | 0 |
| `8f4df681048c74e4958f3e69cde5ac40073866ae` | `test: plot segmentation projections and RGB histogram` | `tests/segmentation_experiments.py` | Gerou as projeções e o histograma. Os oito PNGs e o JSON foram reabertos. | 0 |
| `7e5781e7e2bb46364ac3457e3794cd20b15464e9` | `docs: report graph segmentation method and evaluation` | `docs/development_reports/04_segmentation.md` | Registrou estudo, resultados, limites e defesa com dados conferidos. | 0 |
| `8eaa92866ba26f4a25c65e7effba389ca8e4d13a` | `docs: record segmentation evidence for R05` | `docs/requirements.md` | Ligou R05 às evidências e registrou o estado pendente de R09. | 0 |
| `544280e3c5aa3fd22e87e1cacb99503f63be479c` | `docs: mark graph segmentation stage complete` | `docs/implementation_plan.md` | Registrou entregáveis e conclusão da etapa no plano. | 0 |
| `0c7b7422441a98e0593a7e8b533cf1aa5c74d492` | `docs: record executed segmentation validation` | `docs/validation_plan.md` | Registrou a execução de V01–V02 e a regressão. | 0 |
| `d8d72399d7ba986be26f3dad58d2107e7932522f` | `docs: explain how to reproduce graph segmentation` | `README.md` | Documentou como executar a segmentação e gerar as evidências locais. | 0 |

Antes desta consolidação foram confirmados 15 commits e 15 pushes. O diff
acumulado passou em `git diff --check`. A figura, os materiais do professor e
os nove intermediários ficaram na máquina local. O hash e o resultado do
push desta consolidação são informados no encerramento.

## 9. Estado da entrega

R05 está atendido na Figure1.png oficial. R01–R04 continuam válidos.
A próxima etapa prevista é a remoção de grades, textos e eixos, mediante
autorização explícita.
