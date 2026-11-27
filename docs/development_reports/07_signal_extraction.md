# Relatório de desenvolvimento — Etapa 7: extração de sinais

**Estado: parcial; não atende aos critérios de conclusão da Etapa 7.** A extração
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
