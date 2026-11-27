# Plano de validação

**Estado:** a Etapa 3 validou R01–R04 com 57 casos unitários e 14 ensaios
com os anexos. O [Relatório 03](development_reports/03_correlation_tests.md)
registra as execuções. A Etapa 4 verificou R05 em 21 casos adicionais, com
78 aprovações na suíte completa. Os resultados de V01–V02 estão no
[Relatório 04](development_reports/04_segmentation.md).
A preparação e as verificações preliminares constam nos
[relatórios da Etapa 1](development_reports/01_project_setup.md) e
[da Etapa 2](development_reports/02_correlation.md).
A Etapa 5 executou V03–V05 com 25 casos adicionais e 103 aprovações totais.
Veja o [Relatório 05](development_reports/05_graphical_elements_removal.md).
A Etapa 6 executou V06 nos três painéis oficiais e acrescentou 46 casos.
A suíte completa aprovou 149 casos nos modos `-v` e `-q`, com zero falhas
e zero ignorados. Veja o [Relatório 06](development_reports/06_spatial_filtering.md).
A Etapa 8 confirmou a base de 174 casos e acrescentou 56. A suíte completa
aprovou os 230 casos nos dois modos. A releitura independente cobriu os
7.500 códigos PCM dos três WAVs.

## Política de evidências

Usar Pytest nas etapas autorizadas; arrays pequenos com resultados calculados à
mão são oráculos independentes. Não usar funções proibidas como oráculo ou
implementação. Uma máscara assimétrica é necessária para detectar inversão.
Separar sintéticos de imagens oficiais; guardar materiais e resultados em pastas
ignoradas. Não exigir downloads durante os testes. Testes Pytest dependentes de um anexo ausente devem indicar skip e motivo.
O executor experimental C13 é independente da suíte de rotina e exige
ambos os anexos íntegros para completar os ensaios.

Definir tolerâncias e critérios antes de avaliar a saída final. Os limites abaixo
são propostas de engenharia, sujeitos a justificativa na etapa correspondente;
não foram fixados pelo professor. Guardar comando, versões, entradas, parâmetros,
saída e hash do código de cada execução relevante. Não inventar métricas.

## Correlação — verificações preliminares e validação formal

Na Etapa 2, as verificações pontuais usaram oráculos manuais. Executou-se a
amostra preliminar de C01–C09 e C11–C12, com a cobertura limitada abaixo.
A tabela a seguir mapeia a cobertura confirmada na Etapa 3.

| Cobertura preliminar registrada | Execução na Etapa 2 |
|---|---|
| C01–C03 | Identidades 1×1 e 3×3, máscara zero 2×2 e soma de borda 3×3 sobre imagem 2×2. |
| C04–C07 | Dimensão verificada em cada comparação, incluindo imagem 2×3 e 1×1. Máscaras 2×2 assimétrica, 2×3 e 3×3 maior que a imagem. |
| C08–C09 | Sinais e frações, o produto de dois valores uint8 de 255 e o arredondamento de 0,1 × 0,2. |
| C11–C12 | Entradas somente leitura preservadas. Rejeições de matriz vazia, formas inválidas, texto, complexo, NaN, infinito e overflow. |

Na Etapa 3, `tests/test_correlation.py` cobriu C01–C12 e cinco exemplos
direcionais de Sobel dos slides. Os 57 casos passaram nas duas execuções
do Pytest. C13 foi executado via `python -m tests.correlation_experiments`
com cada imagem em resolução integral.

| Caso | Entrada ou procedimento da Etapa 3 | Critério confirmado | Requisito |
|---|---|---|---|
| C01 Identidade | h=[1] e máscara 3×3 com centro 1 e demais 0 | saída igual à entrada em todos os pixels | R01 |
| C02 Zeros | máscaras zero de tamanhos variados | saída inteiramente zero | R01 |
| C03 Padding | imagem constante 3×4 de valor 2, máscara 3×3 de uns | cantos 8, bordas 12, interior 18 e forma 3×4 | R03 |
| C04 Dimensões | imagens não quadradas, 1×N, N×1 e 1×1 | shape de saída igual ao de entrada | R03 |
| C05 Assimetria | exemplo manual abaixo | distingue correlação de convolução e verifica bordas | R01–R03 |
| C06 Máscaras pares | h 2×2 e 2×4, âncora adotada floor(dim/2) | concordância com soma manual e alinhamento documentado | U01 |
| C07 Variação | 1×3, 3×1, 3×5, 5×3 e máscara maior que I | igualdade com matrizes calculadas à mão | R01 |
| C08 Negativos | intensidades/coeficientes positivos e negativos | preservar sinal; sem truncamento ou uint8 wraparound | R01 |
| C09 Precisão | frações, valores pequenos e grandes em float64 | comparação com rtol=1e-12, atol=1e-12 em casos pequenos bem condicionados | R01 |
| C10 Linearidade | 2I−3J, máscara 2×2 fixa | igualdade dos dois lados com a matriz literal esperada | R01 |
| C11 Não mutação | cópias da imagem e da máscara | entradas intactas após chamada | qualidade |
| C12 Contrato | vazios, não 2D, irregulares, tipos incompatíveis, NaN/Inf e overflow | classes e mensagens conforme o contrato documentado na Etapa 2 | qualidade |
| C13 Anexos | Shapes.png e testpat.1k.color2.tif | integridade conferida. 14 aplicações, com identidades e deslocamento verificados integralmente e oráculos pontuais para todas as máscaras | R04 |

Oráculo manual de C05, conferido na função durante a Etapa 2:

```text
I = [[1, 2],       h = [[1, 2],      âncora = (1,1), índices base zero
     [3, 4]]            [3, 4]]

g(0,0) = 0*1 + 0*2 + 0*3 + 1*4 = 4
g(0,1) = 0*1 + 0*2 + 1*3 + 2*4 = 11
g(1,0) = 0*1 + 1*2 + 0*3 + 3*4 = 14
g(1,1) = 1*1 + 2*2 + 3*3 + 4*4 = 30
g = [[4,11],[14,30]]
```

Para C06, a mesma convenção implica padding superior/esquerdo de 1 e
inferior/direito de 0 numa máscara 2×2. O resultado observado em C05
coincidiu com a matriz acima, calculada na Etapa 1.

## Imagens e curvas: Etapas 4–7

### Critérios da Etapa 6 (V06)

- Validar máscaras gaussianas ímpares com oráculos independentes, soma
  unitária, simetria, impulso e região constante. Verificar a rejeição de
  dimensões ou sigma inválidos e a resposta com extensão por zeros.
- Contabilizar sinal, orientação e magnitude de Sobel em rampas e degraus
  conhecidos. Verificar forma, precisão, integridade das entradas,
  reprodutibilidade e as chamadas à correlação do grupo.
- Comparar a máscara limpa com Gaussiano 3×3 e 5×5 em mais de um sigma,
  Sobel direto e Sobel após cada suavização nos três painéis. Em ROIs
  alinhadas, medir suporte 2D, lacunas entre pixels e respostas de borda,
  observando regiões de repouso, transientes e oscilações densas.
- Aplicar os níveis diagnósticos fixos 0,25, 0,50 e 0,75 à Gaussiana
  para avaliar sensibilidade. Medir retenção de pixels e preencher a
  comparação com observações visuais. Os níveis servem à investigação;
  preservar a máscara original e usar os filtros como informação auxiliar
  quando a limiarização suprimir ou unir estruturas. Sem uma referência
  independente, tratar as medidas como diferenças entre rasters.
- Repetir as operações em memória após aquecimento, cronometrar separadamente
  as alternativas e repetir a suíte completa com os anexos oficiais íntegros.

V06 foi executado. Um teste de delegação verificou uma chamada ao operador
próprio para Gaussiano e duas para Sobel. O oráculo sintético confirmou a
atenuação de um ponto isolado e o preenchimento de uma lacuna conhecida com
a máscara 5 × 5. As quatro Gaussianas e o Sobel direto e encadeado foram
repetidos em Normal, Still e VSD, com uma chamada de aquecimento e três
cronometradas por operação. No VSD, a variante 5 × 5 com sigma de 1,10 px
preencheu 872 de 1.603 separações horizontais de 1–3 px no diagnóstico
a 0,50. As máscaras limpas e réguas exportadas coincidiram por pixel com as
da Etapa 5. Os 103 testes anteriores também passaram em uma execução
isolada. Os níveis diagnósticos servem à comparação 2D.

### Critérios da Etapa 5 (V03–V05)

- Compor camadas sintéticas independentes de curva, grade e outros elementos.
  Desenhar a curva por cima e contar somente os pixels gráficos ainda visíveis.
  Exigir recall e rejeição de gráficos de pelo menos 99% no caso limpo,
  picos e vales exatos e cobertura de todas as colunas desenhadas.
  Reportar precisão, F1 e IoU.
- Nos casos difíceis, exigir preservação da curva conhecida. Testar fragmentos
  desconectados, diagonais, ruído e margens assimétricas. Em contato ambíguo
  de mesma cor, aceitar resíduos sinalizados para evitar cortar o traçado.
- Na Figure1.png íntegra, exigir a ROI e a régua idênticas ao original,
  pelo menos 99% de cobertura da largura detectada e lacunas internas de
  até três colunas. Verificar picos, vales, oscilações, eixos, escalas e
  anotações em cada painel por sobreposição e pontos de controle da imagem
  original. Sem referência densa, reportar somente métricas descritivas.
- Comparar duas execuções e cronometrar 30 chamadas por painel após
  aquecimento, com as ROIs em memória. A suíte anterior deve continuar
  aprovada.

### Critérios da Etapa 4

Na Figure1.png íntegra, exigir três detecções em ordem Normal, Still e VSD,
caixas válidas e verticalmente disjuntas, recortes idênticos às fatias RGB e
igualdade entre duas chamadas. Anotar as caixas de referência pela imagem
original e pela transição entre painel e margem branca, antes de comparar com
a implementação. Incluir a régua temporal e excluir os rótulos externos (a),
(b), (c) e a legenda geral.

Para cada caixa, exigir IoU ≥ 0,99, cobertura da referência ≥ 99% e erro
absoluto de até 2 pixels em cada borda. A tolerância cobre a transição
antialiasada junto ao branco. Conferir visualmente o traçado inteiro, os
extremos, as escalas e as duas marcações temporais extremas em cada recorte.
Registrar detecções ausentes/indevidas e tempos mínimo, mediano e máximo em
30 chamadas sobre a matriz em memória, com uma chamada inicial de aquecimento.
Tempo é uma medida descritiva, sem limite de aceitação.

Em sintéticos de geometria conhecida, exigir detecção exata e rejeição de
entradas inválidas, vazias, com menos ou mais de três gráficos. Testar também
margens brancas assimétricas, deslocamentos e redimensionamentos moderados.

Na execução de V01–V02, a Figure1.png íntegra apresentou três caixas
disjuntas e idênticas às referências independentes, com IoU 1,000, cobertura
de 100% e erro zero. A inspeção dos PNGs confirmou os extremos dos traçados
e as marcações temporais. Os 21 casos passaram, inclusive a resolução
variada e os cenários de falha. V03–V05 foram executados
na Etapa 5, e V06 na Etapa 6. V07–V12 permanecem planejados.

| Caso | Procedimento | Critério / evidência |
|---|---|---|
| V01 Três regiões | Figure1.png e versões sintéticas com três quadros | exatamente três ROIs, ordem correta, sem recortes manuais no pipeline |
| V02 Limites ROI | sobrepor caixas à imagem, revisar e comparar referência de avaliação | conter área útil sem perder extremos; documentar erro de borda em pixels |
| V03 Grade | sintético com curva conhecida + grade, depois imagem oficial | Executado. 1.003 pixels visíveis de grade eliminados no sintético e quatro controles de grade removidos por painel oficial. |
| V04 Textos/eixos | rótulos pretos e azuis, escalas, S1/S2/SM/VSD | Executado. Rótulos desconectados removidos. O teste com contato preservou o sinal e detectou incerteza. |
| V05 Preservação | comparar máscara extraída com curva sintética conhecida | Executado. Precisão, recall, F1 e IoU iguais a 1,000 no sintético sem contato. Figura oficial com cobertura de 99,55% a 100% e sem lacunas internas. |
| V06 Filtragem | impulso, constante, rampa, degraus, estruturas conhecidas, três painéis oficiais e chamadas monitoradas | Executado. Máscaras, sinais, normas, zero padding, uso da correlação própria e preservação da entrada verificados. Comparações 2D e tempos no Relatório 06. |
| V07 Extração | linha, senoide sintética e pico com múltiplos candidatos | erro vertical e continuidade; avaliar VSD separado, sem selecionar só a média |
| V08 Eixo vertical | pontos acima/abaixo da linha de base | amplitude positiva acima; baseline e escala documentadas |
| V09 Tempo | reconhecer decimais, associar rótulos à grade e testar múltiplas marcas | Executado. 11 leituras aceitas por painel, escalas crescentes, duração de 0,500 s e resíduo máximo inferior a 0,687 ms. |
| V10 Lacunas | remover pontos conhecidos de sintético | interpolação mantém observados; erro medido nas lacunas; rejeitar lacunas excessivas |
| V11 Reamostragem | sinal de tempo conhecido e malha uniforme | Executado em sintéticos e na Figure1.png. 2.500 amostras float64 finitas por painel, passo 0,0002 s e estimativas de borda marcadas. |
| V12 Incerteza | variar localização em ±1 pixel | registrar impacto na amplitude e tempo, sem alegar fidelidade acústica original |

Uma referência manual de avaliação, se criada em etapa autorizada, serve somente
para medir o algoritmo; não poderá substituir o processamento automático final.
Não há ground truth acústico neste conjunto. Inspeção visual é necessária, mas
sozinha não deve ser chamada de medida objetiva de fidelidade sonora.

### Primeira execução da Etapa 7

Critérios usados nesta avaliação: arrays sintéticos conhecidos devem apresentar
erro absoluto médio ≤ 0,5 pixel na posição central rasterizada, erro de pico/vale
≤ 0,5 pixel, lacunas internas ≤2 colunas interpoladas linearmente e lacunas
maiores/extremidades mantidas ausentes. Reamostragem sintética deve dar passo
0,0002 s e `round(T·5000)` amostras. Para o raster oficial, registrar cobertura
de colunas e ambiguidade, sem inferir erro acústico. Esses critérios são
decisões de engenharia, não limiares oficiais do professor.

| Verificação | Resultado medido |
|---|---|
| Calibração afim, independente dos tempos da Figure1 | Vetores de teste em coordenadas globais: 17 px → 2,3 s; 117 px → 2,8 s; 67 px → 2,55 s. Erro numérico dentro da tolerância `pytest.approx`; é teste da fórmula, não OCR oficial. |
| Senoide sintética rasterizada | MAE de centro vertical = 0 pixel; pico e vale = ±8 px exatos nos oráculos do raster. |
| Máscara espessa constante e rampa | Centros de bandas recuperados exatamente nos casos artificiais; entrada original preservada. |
| Lacunas | Duas colunas internas interpoladas linearmente; três colunas e as extremidades continuam NaN e sem extrapolação. |
| Reamostragem sintética | 0,5 s, 5.000 Hz: N=2.500, passo 0,0002 s, última posição 0,4998 s e duração N/fs=0,5 s; valores float64 finitos. |
| Painéis oficiais | Normal: 668/669 colunas ocupadas, 1 coluna ausente, 1 ambígua, até 3 faixas/coluna. Still: 666/669 ocupadas, 3 ausentes, 1 ambígua, até 2 faixas. VSD: 668/668 ocupadas, 0 ausentes, 5 ambíguas, até 3 faixas. Nenhuma coluna foi interpolada. |
| Calibração e resultado oficial em segundos | Não executados: nenhuma leitura OCR clássica local estava disponível. Duração e início/fim são nulos no JSON; valores de referência não foram usados como fallback. |
| Aliasing e resolução | Não há duração obtida automaticamente para estimativa por painel. 5 kHz só define malha de saída; não representa resolução informativa do raster nem desfaz aliasing. |

Comandos executados: `python -m pytest -q tests/test_signal_extraction.py`
(10 passaram, 0 falharam, 0 ignorados),
`python -m tests.signal_extraction_experiments` (3 painéis, 3,48 s na execução
registrada). Após os dez novos casos, a suíte completa coletou 159 testes:
`pytest -v` aprovou 159, reprovou 0 e ignorou 0 em 40,10 s; `pytest -q`
aprovou 159, reprovou 0 e ignorou 0 em 29,17 s. O relatório 07 registra
ambos os comandos e versões. Ver também
`outputs/intermediate/signal_extraction/` local.

### Continuação e conclusão da Etapa 7

| Verificação | Resultado medido |
|---|---|
| OCR independente | Decimais sintéticos `27.04`, `8,693` e `5.12` cobrem os dez algarismos e os dois separadores. Variam em largura e altura. A régua vazia é rejeitada. |
| Associação e consistência | Grades regulares e irregulares, texto deslocado, colisão de caixas, escalas decrescentes, extremo ausente ou incompatível e hipótese alternativa sustentada por múltiplas marcas. |
| Figura oficial | Normal 5,665–6,165 s, Still 1,345–1,845 s e VSD 1,085–1,585 s. Todos os 33 rótulos aceitos têm hipótese visual. |
| V10–V11, bordas | Extensão constante configurada em até 2 px, aplicada a 1, 3 e 1 amostra respectivamente. Testes rejeitam lacuna interna e bordas descobertas além da configuração. |
| V11, amplitudes | Valores finitos, amplitudes dentro do intervalo de origem e amostras interiores conferidas por combinação ponderada dos pontos raster adjacentes. |
| V12, incerteza temporal | ±1 px em x corresponde a aproximadamente ±0,75 ms com a escala medida. Os resíduos observados e os índices ambíguos estão nos metadados locais. A incerteza vertical continua visível nas faixas do raster. |

`python -m pytest -q` aprovou 174 testes em 53,72 s, incluindo os 159
anteriores. `python -m tests.time_calibration_experiments` gerou as evidências
em `outputs/intermediate/time_calibration/` e os arquivos NPZ em
`outputs/waveforms/`. Procedimentos e resultados completos no
[relatório da Etapa 7](development_reports/07_signal_extraction.md).

## Áudio: verificações executadas na Etapa 8

| Caso | Verificação executada | Resultado |
|---|---|---|
| A01 Nomes | gerar com `main.py` e conferir os arquivos e os hashes | normal.wav, still.wav e vsd.wav distintos |
| A02 Taxa | ler framerate do WAV e taxa dos NPZ | 5.000 Hz em todos |
| A03 Quantização | verificar códigos manuais, empates, limites e bytes | PCM assinado de 16 bits, little-endian, sem overflow |
| A04 Canais | ler nchannels | 1 em todos |
| A05 Compressão | verificar formato RIFF, código 1 e comptype | PCM sem compressão (NONE) |
| A06 Duração | conferir N/fs e malha original sem deslocamento | 2.500 frames e 0,500 s exatos. Última amostra em 0,4998 s |
| A07 Valores | comparar a releitura com os códigos e um oráculo escalar Python | 7.500 coincidências exatas, zero saturações, erro máximo abaixo de meio passo |
| A08 Silêncio/extremos | testar zero, polaridade, ganho, constantes e clippings intencionais | silêncio preservado, limites respeitados e contagem de saturação correta |
| A09 Corrupção | modificar cabeçalho e payload, truncar e acrescentar bytes | todas as alterações de teste rejeitadas |
| A10 Proveniência | confrontar identificação, tempos, contagens e margens com a calibração | três NPZ preservados, entradas inconsistentes rejeitadas |

| Execução | Coletados | Aprovados | Reprovados | Ignorados | Tempo |
|---|---:|---:|---:|---:|---:|
| `pytest -q` antes de editar | 174 | 174 | 0 | 0 | 52,44 s |
| `pytest -q tests/test_audio_export.py` | 56 | 56 | 0 | 0 | 10,49 s |
| `pytest -v` final | 230 | 230 | 0 | 0 | 77,70 s |
| `pytest -q` final | 230 | 230 | 0 | 0 | 90,57 s |

`compileall -q main.py src tests` e `pip check` passaram no Python 3.11 da
`.venv`. A forma de onda, as métricas, os hashes e a limitação de escuta
estão no [relatório da Etapa 8](development_reports/08_audio_reconstruction.md).

## Integração: verificações da Etapa 9

| Critério | Evidência executada |
|---|---|
| V10. Reconstruir desde a imagem original, em diretório vazio | Duas execuções do CLI produziram os três WAVs. Um teste roda o fluxo com NPZ, metadados e áudio obsoletos no destino e verifica a igualdade com a execução limpa. |
| V11. Comparar a repetição e as Etapas 4–8 | Arrays de máscaras, filtros, trajetória e áudio iguais entre repetições. Dados anteriores preservados em cópia local e confrontados elemento a elemento. |
| V12. Inspecionar a fidelidade ao raster | Sobreposição, distância na coluna, candidatos ambíguos, extremos e amostras de borda. A investigação isolada da escala percentual mede a diferença entre linha de base e grade. |
| V13. Auditar WAV e comparar sinais | Cabeçalhos e 7.500 códigos relidos. Ganho comum, erro de quantização, energia em janelas de 50 ms e espectros calculados dos três áudios. |
| V14. Validar falhas e preservação dos resultados | Entradas ausentes, corrompidas ou incompatíveis, régua ilegível, segmentação insuficiente e falha simulada de publicação. |
| V15. Verificar instalação e dependência do OCR | Clone Windows com venv nova e instalação de requirements.txt. Comparação de Arial, Liberation Sans e fonte padrão do Pillow. |

A comparação visual foi executada. Uma análise independente assistida por IA, comunicada pelo usuário e registrada no relatório 09, descreveu os trechos repetidos e informou RMS e frações de energia acima de 250 Hz para os três WAVs. Ela não substitui a escuta humana, que requer registro de uma pessoa.
O relatório de desenvolvimento reúne resultados, comandos e limitações.
[Relatório 09](development_reports/09_integrated_validation.md)

Na Etapa 10 serão avaliados a consolidação do relatório acadêmico, o PDF, a
impressão e os demais aspectos da entrega.

## Verificação da preparação

Na Etapa 1, executar compilação, imports das dependências e dos módulos, inspeção
AST somente docstrings, pip check, abertura dos materiais, hashes, git check-ignore
e comparação de HEAD local/remoto. Pytest pode retornar código 5 por não haver
testes coletados: isso não é aprovação e é esperado para a estrutura documental.
Resultados reais e comandos completos pertencem ao relatório da etapa.
