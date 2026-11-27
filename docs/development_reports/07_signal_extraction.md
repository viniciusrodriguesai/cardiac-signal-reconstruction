# Relatório de desenvolvimento — Etapa 7: extração de sinais

**Estado atual: Etapa 7 concluída**, com R09 e R10 atendidos na execução
descrita na seção 11.

**Estado registrado na primeira execução.** A extração
espacial foi implementada e executada nos três painéis. A leitura automática
dos valores decimais da régua não foi concluída. Por isso, não foram atribuídos
tempos às séries oficiais nem executada sua reamostragem a 5.000 Hz. Nenhum
WAV foi criado.

## 1. Identificação, escopo e fontes

Trabalho de Processamento Digital de Imagens, UFPB 2026.2, professor Leonardo.
Escopo autorizado: Etapa 7, R09–R10. A especificação oficial local (`docs/references/Especificacao_do_Trabalho_Pratico.pdf`)
foi consultada e prevalece; R09 pede ler o eixo temporal, mapear duração e
convertê-la, R10 pede reamostrar/interpolar. A exigência de 5.000 Hz, os limites
contra IA/deep learning, não fabricar dados e não exportar WAV nesta etapa vêm
das instruções do projeto/usuário. A resolução e a representação em unidades
de pixel são decisões de implementação.

Materiais examinados: `docs/requirements.md`, `docs/implementation_plan.md`,
`docs/validation_plan.md`, relatórios 01–06; Figure1.png RGB, 707 × 867,
SHA-256 `46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b`;
artefatos locais de segmentação, pré-processamento e filtragem. O hash confirma
a identidade previamente registrada. Os PDFs oficiais e anexos permaneceram
em diretórios ignorados.

Slides locais `PDI2026.2.pdf`, páginas físicas 124–127, 391 e 405–420, foram
consultados com extração de texto. As páginas 124–127 distinguem discretização
espacial, amostragem e quantização; a p. 391 relaciona N amostras a N−1
intervalos; pp. 405–420 demonstram a ambiguidade de frequência/aliasing em
senoides amostradas. Não se afirma leitura das 465 páginas completas.

## 2. Requisitos, entradas e preservação

- R09: pendente. Os valores numéricos dos marcadores não foram lidos
  automaticamente; sem eles, t₀, t₁ e a duração permanecem desconhecidos.
- R10: parcial. Há primitivas genéricas para extração, interpolação, conversão
  vertical e reamostragem, com testes sintéticos. A série temporal oficial
  depende de R09 e não foi produzida.
- R11–R12 (WAV/PCM): permanecem para a Etapa 8. Não foram alterados nem usados.
- A máscara limpa continua a entrada principal. Gaussiano e Sobel não foram
  usados como amplitude; os intermediários anteriores ficaram intactos.
- Não foram inseridos valores de referência, coordenadas da Figure1 ou unidades
  físicas na lógica de cálculo.

As caixas observadas (x₀,y₀,x₁,y₁, fim exclusivo) e a área interna local da
plotagem são:

| Painel | ROI global | Plotagem local na ROI | Forma da plotagem (H×W) |
|---|---|---|---:|
| Normal | (10, 5, 701, 248) | (22, 0, 691, 229) | 229×669 |
| Still | (10, 276, 701, 504) | (22, 0, 691, 213) | 213×669 |
| VSD | (9, 531, 700, 759) | (20, 2, 688, 214) | 212×668 |

O eixo x local começa no primeiro índice da fatia; para obter x global somam-se
a origem x da ROI e o início x da caixa da plotagem. O final da caixa é
exclusivo; a distância entre centros dos pixels extremos é W−1, não W. A ROI
completa também contém moldura/régua; não se deve interpretá-la inteira como
duração do gráfico.

## 3. Fundamentação matemática

### Calibração temporal

Com dois marcadores reconhecidos (x₀,t₀) e (x₁,t₁), a transformação afim é

`t(x) = t₀ + (x − x₀) (t₁ − t₀)/(x₁ − x₀)`.

x₀/x₁ são coordenadas horizontais globais dos centros das marcas; t₀/t₁ são
os valores que a régua efetivamente imprime, em segundos. A escala é
α=(t₁−t₀)/(x₁−x₀), em s/pixel. Mais marcas permitiriam ajustar uma reta e
inspecionar resíduos, mas a implementação atual não dispõe de valores OCR
confiáveis. `TimeCalibration` implementa a transformação e valida marcas
finitas, crescentes e não degeneradas; seus testes usam números sintéticos
distintos dos três intervalos independentes fornecidos para inspeção.

Erro horizontal de localização δx propaga para δt≈αδx. Se os dois marcadores
têm incertezas independentes σx₀,σx₁ e os tempos forem tomados como exatos,
uma primeira aproximação é
`σ²_t(x) ≈ α²[(1−u)²σ²x₀ + u²σ²x₁]`, com u=(x−x₀)/(x₁−x₀). A espessura/antialiasing
do traço também produz incerteza de x e de y; não se deve reportar precisão
menor que o raster permite.

As referências independentes indicam 0,500 s para cerca de 668–669 pixels de
largura, o que corresponderia aproximadamente a 0,75 ms/pixel se a largura
inteira fosse útil. Esse cálculo é apenas ordem de grandeza derivada da
referência de validação, não uma calibração detectada. Os marcadores ocupam
somente partes da régua; a resolução temporal oficial permanece não medida.
Uma taxa de saída de 5.000 amostras/s não aumenta essa resolução espacial.

### Amplitude, pixels e ambiguidade

Índices y aumentam de cima para baixo. Foi usada amplitude relativa
`a(y)=k(y_base−y)`, com k=1 unidade de pixel, sem unidade acústica ou física.
y_base é a linha de maior suporte da máscara limpa no painel (estimada nos
artefatos locais); pontos acima são positivos e abaixo negativos. Esta escolha
preserva diferenças de amplitude observadas entre painéis. Nenhuma normalização
independente para [−1,1] foi aplicada. Múltiplos trechos verticais contíguos
numa coluna são preservados como candidatos; sua faixa mínima/máxima, contagem
e ambiguidade são retornadas.

Por coluna, pixels verticais consecutivos são agrupados em bandas e a mediana
da banda representa seu centro raster. Um caminho de menor custo de salto
seleciona candidatos ao longo de cada trecho horizontal contínuo. O caminho é
determinístico e não usa gradiente como amplitude. Todavia, o critério de
continuidade não resolve toda ambiguidade geométrica: picos quase verticais
podem colapsar em uma coluna e duas oscilações vizinhas podem ser indistinguíveis.
Os extremos e a contagem ficam disponíveis para revisão; o traçado selecionado
não é prova de que toda oscilação original foi recuperada.

Complexidade: projetar as colunas e agrupar pixels custa O(HW). Se cada coluna
tem no máximo C faixas candidatas, a programação dinâmica de continuidade custa
O(WC²) e armazena O(WC) estados; na prática C é pequeno. A interpolação percorre
O(W) posições. A reamostragem linear usa O(M+N) operações aproximadamente,
onde M é o número de pontos de entrada e N o número de saída.

### Lacunas e reamostragem

Somente lacunas internas com até duas colunas podem ser preenchidas linearmente,
e cada índice preenchido recebe `interpolated=True`. Extremidades e lacunas
maiores permanecem NaN; a interpolação não extrapola. A reamostragem recusa
valores ausentes, tempos não crescentes e cobertura temporal insuficiente.

Para fs=5.000 Hz, Δt=1/fs=0,0002 s. A malha é [0,T), com N=round(T·fs),
t[n]=n/fs. Para T=0,5 s, N=2.500; o contêiner teria N/fs=0,5 s e a separação
entre primeira e última amostras (N−1)/fs=0,4998 s. São grandezas distintas.
Interpolação linear estima valores entre pontos; reamostragem os avalia em uma
malha uniforme. Nenhuma delas recria informação perdida na imagem. O teorema
de Nyquist limita a reprodução sem aliasing a frequências abaixo de fs/2 para
um sinal apropriadamente limitado em banda. Uma figura raster não fornece o
sinal contínuo nem garante antialiasing; a largura de centenas de pixels é
muito menor que 2.500 pontos em 0,5 s. Reamostrar para 5 kHz não recupera os
ciclos que o gráfico não separa.

## 4. Métodos investigados e escolha parcial

Métodos clássicos considerados: média/mediana da coluna inteira (misturam
ramificações); centro de faixas contíguas; rastreamento local/DP por continuidade;
componentes conexos; gradientes Sobel; esqueletização. O código atual usa
centros das faixas e caminho de continuidade. Não usa o centro geométrico de
todos os pixels porque o VSD pode conter mais de uma oscilação na mesma coluna;
não usa Sobel como sinal, pois Sobel mede mudança espacial; não usa esqueletização,
que poderia apagar ou juntar ramos próximos sem benefício demonstrado. A máscara
limpa permanece intacta.

Pseudocódigo implementado:

```text
para cada coluna x:
    agrupar linhas azuis adjacentes em bandas
    guardar centro mediano de cada banda e os extremos
em cada trecho sem coluna vazia:
    usar programação dinâmica para escolher o caminho de menor custo de salto
marcar colunas com mais de uma banda como ambíguas
interpolar apenas lacunas internas de até duas colunas
converter y em deslocamento vertical relativo à linha de base
```

OCR clássico foi avaliado como necessário para os números da régua. Não havia
executável OCR clássico local disponível. O catálogo Winget identificou
Tesseract OCR, mas a instalação interativa terminou com erro `0x800704c7`;
nenhum OCR foi adicionado ao projeto e nenhum serviço externo/modelo de IA foi
usado. Projeções binárias dos pixels escuros da régua são exportadas para
inspeção, mas seus grupos ainda não identificam os decimais. Geometria de ticks
sozinha fornece espaçamento, não a origem absoluta em segundos. Por isso, o
algoritmo deve falhar claramente neste ponto; não substitui a leitura ausente
pelos valores visuais de referência.

## 5. Resultados experimentais

### Figure1.png

Execução `python -m tests.signal_extraction_experiments`, com Python 3.11.0,
NumPy 2.2.6, OpenCV 4.12.0 e Pillow 12.0.0. Tempo total observado: 3,48 s
(um ensaio, incluindo processamento/renderização, sem caracterizar desempenho
estatístico). Resultados da máscara limpa recortada à plotagem:

| Sinal | Pixels | Colunas ocupadas | Vazias | Ambíguas | Máx. faixas/coluna | Mediana pixels/coluna |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 7.511 | 668/669 | 1 | 1 | 3 | 5 |
| Still | 6.276 | 666/669 | 3 | 1 | 2 | 5 |
| VSD | 19.083 | 668/668 | 0 | 5 | 3 | 19 |

Nenhuma lacuna curta foi interpolada: ausências observadas estão nas
extremidades ou não eram lacunas internas elegíveis. A inspeção visual das
sobreposições mostra linha de base, transientes S1/S2, trem oscilatório SM e
estrutura densa do VSD acompanhados pelo caminho. Isso é avaliação qualitativa,
não métrica de alinhamento nem medida acústica. A saída VSD torna visíveis os
maiores candidatos verticais, porém a leitura de uma só trajetória em pixels
ambíguos continua incerta.

Tempos detectados, início/fim e duração: **não disponíveis**. Quantidade de
amostras temporais oficiais: **não produzida**. Amostras interpoladas: 0 em
cada painel nesta execução. Amostras oficiais reamostradas a 5.000 Hz: **0**.
Os marcadores independentes continuam sendo apenas referência para validar uma
futura leitura automática.

### Dados sintéticos

Dez novos testes verificam transformação afim com marcadores arbitrários,
rejeição de calibração degenerada, inversão y, linha constante espessa, rampa,
senoide rasterizada, múltiplos candidatos, lacunas curtas/longas, extremidades,
intervalo uniforme, N, float64, rejeições e processamento dos três painéis
oficiais. A senoide sintética usa um oráculo matemático independente do
rastreador: MAE de posição = 0 pixel para o centro já rasterizado; pico e vale
de ±8 pixels foram preservados. Isso não mede erro frente à curva contínua sem
rasterizar. Lacunas de duas colunas foram preenchidas; lacunas de três e bordas
permaneceram NaN. Em meio segundo sintético, 2.500 valores finitos foram gerados.

Não se calculou RMSE contra áudio original porque ele não existe neste projeto.
Cobertura e distância visual descrevem correspondência ao raster, não fidelidade
acústica. Não houve experimento de várias escalas de VSD para escolher
parâmetros; os parâmetros são simples e a máscara da Etapa 6 foi mantida.

## 6. Problemas encontrados e correções

1. O primeiro ensaio em máscara oficial revelou uma coluna vazia na borda: o
   rastreador corretamente deixou NaN, mas o mapeador vertical recusava NaN.
   Foi corrigido para preservar NaN como ausência e rejeitar infinitos. O teste
   oficial cobre a situação.
2. Um teste inicial assumia que somente VSD teria colunas ambíguas. A medição
   mostrou uma coluna ambígua também em Normal e Still; a expectativa do teste
   foi substituída por uma verificação coerente: a máscara de ambiguidade é
   exatamente `candidate_count > 1` em cada painel.
3. Não havia OCR clássico local. O intento de instalação do Tesseract falhou;
   calibração, duração e reamostragem oficial foram deliberadamente deixadas
   pendentes. As referências de 0,5 s não viraram valores de execução.

## 7. Validação executada

Referência antes da alteração: 149 aprovados, 0 reprovados, 0 ignorados em
`pytest -v` (18,98 s) e `pytest -q` (14,08 s). Após a implementação, os modos
completos coletaram 159 testes: `pytest -v` 159 aprovados, 0 reprovados,
0 ignorados em 40,10 s; `pytest -q` 159 aprovados, 0 reprovados, 0 ignorados
em 29,17 s. Ambiente: Python 3.11.0, pytest 8.4.2; Windows 10. Não há
regressão automatizada observada. O executor oficial dos três painéis levou
3,48 s na execução registrada. Não se repetiram benchmarks demorados.

Comandos executados (prefixados pelo interpretador `.venv`):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m tests.signal_extraction_experiments
```

## 8. Arquivos, resultados e Git

Código: `src/signal_extraction.py`. Testes: `tests/test_signal_extraction.py`.
Executor: `tests/signal_extraction_experiments.py`. Registros documentais:
README, requirements, plano de implementação, plano de validação e este relatório.
Resultados gerados localmente e ignorados pelo Git:

- `outputs/intermediate/signal_extraction/{normal,still,vsd}/`: máscara,
  régua original, máscara de ambiguidade e sobreposição do caminho;
- `outputs/intermediate/signal_extraction/signal_extraction_metadata.json`:
  caixas, contagens, diagnóstico de leitura temporal pendente e limitações;
- `outputs/waveforms/{normal,still,vsd}/extracted_pixel_coordinates.npz`:
  x/y local/global, amplitudes em pixel, observados, interpolados, ambiguidade,
  extremos e contagem de candidatos. Não são séries finais em segundos.

Os arquivos em `outputs/` são locais; nenhum original/material restrito foi
adicionado ao Git. Commits e pushes desta etapa após o HEAD inicial `898d5d6`:

| Hash | Mensagem | Arquivos/justificativa | Push |
|---|---|---|---|
| `fc8cd45` | `feat: implement waveform extraction and resampling primitives` | primitivas float64 em `src/signal_extraction.py` | confirmado |
| `c440a2b` | `test: verify signal extraction primitives` | oráculos sintéticos iniciais | confirmado |
| `d4fddfe` | `fix: preserve missing amplitude columns in extraction` | NaN nas bordas e integração oficial | confirmado |
| `c89fab6` | `feat: export official waveform extraction diagnostics` | executor para artefatos locais e contagens | confirmado |
| `ea4575b` | `docs: update signal extraction requirement evidence` | R09 pendente, R10 parcial | confirmado |
| `c4e4a57` | `docs: record partial signal extraction stage status` | plano mantém etapa incompleta | confirmado |
| `9b0298b` | `docs: update project status for signal extraction` | README reflete situação real | confirmado |
| `9f8e2ae` | `test: measure synthetic waveform raster error` | mede erro contra oráculo raster sintético | confirmado |
| `2d82249` | `docs: record partial signal extraction validation` | critérios, métricas e limites observados | confirmado |
| `26ad87d` | `docs: record full signal extraction test runs` | atualiza `docs/validation_plan.md` com 159 aprovações em `-v` e `-q` | confirmado |

O hash do commit deste relatório deve ser informado no encerramento, sem
autorreferência dentro do próprio documento.

## 9. Preparação para apresentação: perguntas e respostas

| Pergunta | Resposta tecnicamente correta neste estado |
|---|---|
| Como uma imagem vira um sinal? | Seleciona-se a máscara do traço, obtêm-se candidatos por coluna e acompanha-se uma trajetória; depois coordenadas viram amplitude relativa e tempo calibrado. A última conversão ainda aguarda leitura dos decimais. |
| Como interpretar a escala temporal? | Detectar centros de marcadores, ler seus rótulos e ajustar t(x). A fórmula está implementada; a leitura automática oficial não. |
| Por que inverter y? | O índice aumenta para baixo, mas amplitude positiva é para cima; por isso a(y)=k(y_base−y). |
| Qual amplitude escolher com pixels múltiplos? | Agrupar bandas contíguas, escolher caminho coerente entre colunas e marcar colunas com várias bandas; esse critério ainda tem ambiguidades. |
| Como preservar picos? | Usar a máscara original e inspecionar candidatos/extremos; não suavizar a máscara nem usar Sobel como amplitude. A resolução raster continua limitante. |
| Como preencher lacunas? | Interpolação linear só até duas colunas internas, com indicador separado; extremos e lacunas longas ficam ausentes. |
| Amostragem é reamostragem? | Amostragem converte uma grandeza contínua em pontos; reamostragem interpola pontos existentes numa nova malha uniforme. |
| Por que 5.000 Hz? | É a taxa definida pelo professor para o áudio futuro; não é a frequência espacial do gráfico e não recupera detalhes que a imagem não mostra. |
| Quantas amostras em 0,5 s? | `N=T fs=2500`; sob [0,T), a última amostra é 0,4998 s e a duração N/fs é 0,5 s. É demonstração sintética, não duração automaticamente obtida dos painéis. |
| Qual relação entre pixels e tempo? | α=(t₁−t₀)/(x₁−x₀); cada pixel tem incerteza, que se propaga multiplicando-se por α. Ainda não há α medido automaticamente. |
| Interpolação recupera informação perdida? | Não; apenas estima entre valores próximos observados. |
| O que é aliasing? | Frequências diferentes podem resultar nos mesmos pontos amostrados se a taxa for insuficiente; Nyquist exige taxa maior que duas vezes a maior frequência limitada em banda. |
| Por que VSD é mais difícil? | Há mais pixels por coluna, oscilações próximas e até três bandas separadas; a projeção vertical simples mistura ramos. |
| Quais limitações? | Raster e espessura limitam resolução, a gravação original não existe para comparação e segmentos quase verticais podem ser ambíguos. Não serve para diagnóstico. |
| Como provar calibração automática? | Ainda não se pode provar: esta etapa parcial não leu os decimais automaticamente. Testes da fórmula não são evidência de OCR. |

## 10. Pendências e conclusão

Continuam pendentes: reconhecer números da régua por método clássico confiável;
detectar/associar marcadores temporais e verificar múltiplas âncoras; obter
início, fim, duração e escala para cada painel; comparar com as referências
independentes sem usá-las no algoritmo; propagar incerteza temporal; mapear as
trajetórias em tempo; avaliar lacunas internas relevantes; produzir três séries
em [0,T) a 5 kHz; fazer análises sintéticas mais amplas; concluir testes e
relatório detalhado sem limitar o estado a “parcial”. R11–R12 e WAVs permanecem
na Etapa 8 autorizada separadamente.

A Etapa 7, portanto, não está concluída. O resultado utilizável agora é uma
representação espacial float64 das três curvas com colunas observadas e
ambíguas explicitadas, não três sinais temporais calibrados. Figure1.png tem
resolução espacial limitada; 5 kHz não recuperaria conteúdo ausente; não há
garantia de recuperação acústica perfeita nem uso diagnóstico.

## 11. Continuação em 27/11/2026

A autorização da Etapa 7 cobre R09–R10, desde a leitura automática das réguas
até a validação das séries em ponto flutuante. O enunciado oficial (p. 1,
Requisito 2, item 4) pede leitura do eixo, mapeamento em segundos e reamostragem
a 5.000 Hz. A Etapa 8 abrange a quantização PCM e a exportação WAV.
Esta sessão começou em a8aaaeb, com 120 commits e 159 testes aprovados.
Foram reutilizados os recortes RGB, as máscaras de grade e os arquivos da
extração espacial. A Figure1.png manteve o SHA-256 da seção 1.

### 11.1 Investigação das réguas

As réguas RGB preservadas medem 691 × 15 px em Normal e VSD e 691 × 16 px
em Still. As ampliações por vizinho mais próximo mostraram algarismos
sem serifa de cerca de oito pixels de altura, hastes com cerca de um a dois
pixels de largura, pouco espaço entre dígitos e pontos de baixo contraste
junto à linha de base. O fundo local típico é próximo de 240 em níveis de
cinza. Em Normal, o primeiro grupo numérico ocupa aproximadamente 25
colunas na projeção. A palavra “seconds” ocupa uma região separada entre
duas marcas. Os rótulos adjacentes a essa palavra estão deslocados, de modo
que o centro da caixa de texto e o centro da marca diferem.

Foram salvas ampliações em RGB, contraste aumentado com inversão e máscaras
com limiares 128, 165, 205 e 228. Em Normal, 128 separou partes de um mesmo
algarismo, e 165 uniu vários glifos fracionários. Com 205 e 228 apareceram
junções adicionais e partes da moldura. Componentes conexos e projeções
ajudaram a delimitar a linha e os grupos. A segmentação de cada dígito
passou a depender do encaixe dos modelos, pois o limiar ou uma coluna branca
entre todos os caracteres seriam instáveis. A ampliação mostrou os pixels
do raster com mais clareza.

A comparação inicial por células em cinza confundiu alguns 8 e 9 e, em
alguns encaixes, ponto e vírgula. O segundo ensaio pontuou a palavra
recomposta, compartilhando origem, avanço entre dígitos e linha de base.
O Arial normal teve menos trocas de primeiro candidato que o Aileron
embutido no Pillow no ensaio oficial. Uma leitura inicial em Normal chegou
a sugerir 6.1656 no último grupo por encaixar uma célula estreita extra.
A faixa plausível de largura por altura e de extensão total da caixa
eliminou essa segmentação. Um caso sintético com vírgula revelou outro
problema. A pequena cauda do separador ampliava a altura estimada dos
algarismos. O método passou a estimar a altura a partir das linhas com
suporte substancial de tinta, preservando a margem da vírgula na comparação.

Foram conferidos o PATH e os diretórios usuais de instalação do Tesseract
no Windows, inclusive os diretórios locais de programas e pacotes Winget.
Nenhum executável ou instalação parcial foi encontrado nessas consultas.
A tentativa anterior e seu erro 0x800704c7 permanecem na seção 6. O
reconhecimento por modelos resolveu o bloqueio com as dependências
existentes. A documentação do Tesseract 5 distingue o motor neural LSTM
do motor legado e informa que os dados do legado vêm do conjunto
compatível tessdata. A escolha adotada dispensa instalação, motor externo
e intervenção manual. [Qualidade de entrada](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)
e [motores do Tesseract](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html).

### 11.2 Reconhecimento numérico e calibração

O módulo src/decimal_recognition.py gera isoladamente modelos para
0–9, ponto e vírgula a partir de fonte tipográfica. Usa Arial quando
disponível, com busca de Liberation Sans e Aileron como alternativas de
fonte. O executor também aceita um TTF explícito. A execução oficial
validada foi em Arial. Os modelos surgem de desenhos independentes da
figura. A rasterização usa modelos com quatro fases por eixo e converte
cada célula para resolução nativa pela média de área. A dispersão da
tinta nos modelos é aproximada por suavização Gaussiana separável com
a correlação do grupo. A imagem oficial preservada entra como régua RGB.

A conversão para cinza e a mediana de cada linha estimam a intensidade
do fundo. As projeções localizam palavras, e o classificador considera
de dois a seis algarismos com um separador decimal entre eles. O
encaixe compara fases subpixel, altura, largura e posição do separador.
Para a tinta da célula $I$ e um modelo $M$, minimiza-se
$\lVert I-aM\rVert_2^2$. O ganho ótimo é
$a=\langle I,M\rangle/\langle M,M\rangle$, o que reduz a influência de
contraste. Os melhores encaixes por célula são combinados, e a palavra
recomposta é pontuada por

$$
E = 1 - \frac{\langle I,M\rangle^2}
                 {\langle I,I\rangle\langle M,M\rangle}.
$$

Considera-se a menor pontuação como melhor encaixe. A margem registrada
é a diferença entre os erros dos dois melhores valores numéricos. Ela
mede separação de candidatos e não é uma probabilidade. Limiarizar antes
da comparação descartaria intensidades úteis entre glifos, como ficou
visível nas junções. A comparação em cinza conservou essas intensidades.

Em src/time_calibration.py, a projeção vertical da máscara de grade
localiza marcas internas. Grupos de colunas próximos são agregados e
seus centros são ponderados pela fração de linhas que contêm grade.
Uma reta de mínimos quadrados relaciona esses centros aos índices das
marcas. Ela estima o centro das duas marcas externas e exige que ambos
sejam coerentes com os limites da plotagem. A associação usa a
distância entre o centro da palavra e a marca mais próxima. A tolerância
é 32% da menor distância para uma marca vizinha. A palavra “seconds”
fica fora dessa tolerância nos três painéis.

A progressão crescente é inferida de pares das melhores leituras. Cada
valor aceito precisa aparecer entre as hipóteses da sua própria
imagem, inclusive nas duas extremidades, com erro de até 0,34 e
diferença de até 0,045 do menor erro local. O ajuste exige apoio visual
de pelo menos 80% das marcas e concordância da primeira leitura em
pelo menos 60%, com mínimos de quatro e três respectivamente. Escalas
concorrentes com apoio igual e perda visual muito próxima são
rejeitadas. Os resíduos da projeção e da transformação temporal devem
ser compatíveis com 1,5 pixel de tolerância. Rótulos sem candidato
compatível permanecem ausentes na evidência. Os intervalos esperados da
Figure1 aparecem como oráculos nos testes e não são usados pelo ajuste.

### 11.3 Resultados medidos

As hipóteses aceitas a partir das imagens, em segundos, foram:

| Sinal | Rótulos aceitos em ordem crescente |
|---|---|
| Normal | 5,665 · 5,715 · 5,765 · 5,815 · 5,865 · 5,915 · 5,965 · 6,015 · 6,065 · 6,115 · 6,165 |
| Still | 1,345 · 1,395 · 1,445 · 1,495 · 1,545 · 1,595 · 1,645 · 1,695 · 1,745 · 1,795 · 1,845 |
| VSD | 1,085 · 1,135 · 1,185 · 1,235 · 1,285 · 1,335 · 1,385 · 1,435 · 1,485 · 1,535 · 1,585 |

| Sinal | Marcas extremas em x global (px) | Escala (ms/px) | Resíduo máximo / RMSE (ms) | Duração (s) | Amostras a 5.000 Hz |
|---|---:|---:|---:|---:|---:|
| Normal | 32,102 a 699,339 | 0,74936 | 0,618 / 0,322 | 0,500 | 2.500 |
| Still | 32,350 a 697,987 | 0,75116 | 0,686 / 0,301 | 0,500 | 2.500 |
| VSD | 28,748 a 695,503 | 0,74990 | 0,352 / 0,165 | 0,500 | 2.500 |

Trinta das 33 melhores leituras locais foram mantidas. Em Normal, o ajuste
selecionou 6,065 (segunda hipótese local, erro 0,14597) e 6,165 (quarta,
0,25264), diante de 8,065 e 8,165 como primeiras hipóteses. As margens
entre os dois melhores valores nesses grupos foram 0,00099 e 0,00538.
Em VSD, 1,085 (segunda hipótese, erro 0,07706) foi aceito no lugar da
primeira hipótese 1,095, com margem de 0,00057. Todas as leituras
selecionadas têm suporte na imagem correspondente. O resíduo máximo
em cada painel é inferior à duração equivalente a um pixel horizontal.
Um deslocamento de ±1 px em x representa cerca de ±0,75 ms.

### 11.4 Traçados e tratamento das extremidades

As amplitudes originais e as máscaras de pontos observados, interpolados
e ambíguos foram preservadas nos arquivos da série raster. O tempo
relativo usa $(x-x_0)\alpha$. A saída é obtida por interpolação linear
entre amostras adjacentes na malha semiaberta $[0;0{,}500)$, com passo de
0,0002 s. A última posição é 0,4998 s e N/fs vale 0,500 s. O controle de
cobertura verifica o último ponto efetivo da malha, inclusive quando
N é arredondado para baixo.

Não houve lacunas internas a preencher nos três traçados. Normal e
Still têm uma e três colunas ausentes à direita, respectivamente.
Em VSD, a primeira coluna observada fica cerca de 0,25 px à direita
da marca estimada. Foi adotada a extensão constante explícita de
no máximo dois pixels nas bordas, usando a amplitude observada mais
próxima. O limite é uma decisão de engenharia baseada na resolução
da imagem. Cada ponto estendido recebeu o indicador boundary_held.
Os índices com extensão foram 2499 no Normal, 2497–2499 em Still e
0 em VSD. O caminho original permaneceu float64. O raster subjacente
conserva NaN nas colunas sem observação, e as séries finais têm zero
valores não finitos. A interpolação linear mantém a escala relativa e
pode atenuar os extremos amostrados entre posições da nova malha.

| Sinal | Faixa raster (px) | Faixa a 5.000 Hz (px) | Colunas ambíguas |
|---|---:|---:|---:|
| Normal | −52,50 a 64,50 | −51,85 a 62,15 | 1 |
| Still | −46,50 a 44,50 | −46,02 a 44,17 | 1 |
| VSD | −46,50 a 46,00 | −45,60 a 45,08 | 5 |

A amostragem raster equivale a cerca de 1.330 posições horizontais por
segundo. A malha de 5 kHz densifica a representação e mantém a unidade
relativa em pixels. Detalhes acústicos e oscilações não resolvidas na
imagem continuam indisponíveis.

### 11.5 Verificações e arquivos

Ambiente comprovado: Python 3.11.0, NumPy 2.2.6, OpenCV 4.12.0,
Pillow 12.0.0, Matplotlib 3.10.7, pytest 8.4.2 e fonte Arial regular
instalada no Windows. A suíte completa terminou em 53,72 s, com 174
aprovados, zero falhas e zero testes ignorados. Isso inclui os 159
casos da primeira execução. Os 15 novos casos cobrem os dez algarismos
e ambos os separadores em decimais sintéticos renderizados de forma
independente, altura/largura variadas, associação, grades e leituras
incompatíveis, falta de extremos, bordas, preservação de amplitudes e
a reprodução oficial dos três painéis. A releitura dos NPZ confirmou
a igualdade dos arrays raster, os 2.500 valores float64 finitos, as
máscaras de margem e o SHA-256 da imagem. O último executor de
evidências registrou 23,40 s, incluindo a geração de figuras. A pasta
de saídas foi conferida sem presença de WAV.

~~~powershell
pdftotext -layout docs/references/Especificacao_do_Trabalho_Pratico.pdf -
Get-Command tesseract -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m py_compile src/decimal_recognition.py
.\.venv\Scripts\python.exe -m py_compile src/time_calibration.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_signal_extraction.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_time_calibration.py -k 'not official'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m tests.time_calibration_experiments
git check-ignore data/raw/Figure1.png outputs/waveforms/vsd/resampled_5000hz.npz
git ls-remote origin refs/heads/main
gh repo view --json visibility
~~~

As ampliações da investigação são locais em
outputs/intermediate/signal_extraction/investigation/. O diretório
outputs/intermediate/time_calibration/ contém réguas RGB 4×, glifos
segmentados, modelos em PNG/NPZ, comparativo com eixos comuns, gráficos
de ajuste e os metadados com cada posição, pontuação, hipótese
selecionada, ordem de seleção e resíduo. Em outputs/waveforms/, cada
painel tem extracted_time_series.npz e resampled_5000hz.npz. O Git
continua ignorando essas evidências e os materiais restritos.

### 11.6 Commits da continuação

Cada alteração foi preparada com staging seletivo, inspecionada com
git diff e git diff --cached, e enviada imediatamente. Foi confirmado
o push de todos os commits anteriores a este relatório. O repositório
continua privado e a branch é main, com origin/main como upstream.

| Commit | Alteração | Verificação pertinente |
|---|---|---|
| c9df4e3 | Cobertura real da malha | dez testes originais de extração |
| 3a865a3 | Tempos raster e estimativa explícita de borda | dez testes originais de extração |
| d3b98f4 | Reconhecimento clássico por modelos | ensaios nas três réguas e compilação |
| f57e689 | Associação e consistência temporal | ensaio dos três painéis e compilação |
| a7ace13 | Altura dos dígitos na presença de vírgula | 14 casos direcionados |
| ff7209c | Exportação de resultados locais | executor dos três painéis |
| 65f841c | Oráculos independentes e regressões | suíte completa de 174 testes |
| 806c712 | Uso e saídas no README | revisão do diff e dos caminhos |
| fca0a1c | Rastreabilidade de R09–R10 | comparação com os metadados |
| d76a8e6 | Plano de implementação atualizado | revisão de escopo e saídas |
| aa497d4 | Plano de validação atualizado | comparação com a suíte e os metadados |

### 11.7 Perguntas para a apresentação

| Pergunta | Resposta |
|---|---|
| Qual é a origem dos modelos de dígitos? | Uma fonte tipográfica rasterizada separadamente. O alfabeto do classificador contém dez algarismos e dois separadores. |
| Como validar um 6 que parece 8? | Conferir as hipóteses de imagem com a progressão crescente sustentada pelas demais marcas. O 6 precisa estar entre as hipóteses daquela caixa. |
| Por que calibrar com marcas e caixas de texto? | O centro de algumas caixas é deslocado para acomodar “seconds”. A grade estabelece x e o OCR estabelece o tempo impresso. |
| O que acontece se a última leitura ficar ilegível? | A calibração falha explicitamente se a última marca não tiver hipótese visual coerente. |
| Por que há amostras marcadas nas bordas? | Até dois pixels podem ficar sem amplitude após alinhamento com a grade. A extensão constante copia a observação mais próxima e marca cada amostra afetada. |
| Por que o pico raster pode ser maior que o pico reamostrado? | Um ponto extremo pode cair entre dois instantes da malha de 5.000 Hz. A interpolação linear fica no intervalo dos vizinhos. |
| O que representa 0,500 s? | É a diferença entre os valores aceitos das duas marcas extremas de cada janela exibida. |

R09 e R10 foram atendidos na Figure1.png. A calibração foi obtida
automaticamente nos três painéis e cada série foi validada na malha de
5.000 Hz. A quantização PCM e a exportação de áudio permanecem na Etapa 8.
