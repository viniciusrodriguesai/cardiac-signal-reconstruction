# Etapa 9 — Validação integrada, auditoria técnica e correções

## 1. Identificação e escopo

Trabalho de Processamento Digital de Imagens, UFPB 2026.2, professor Leonardo. Validação realizada em 27/11/2026. A Etapa 9 integrou o processamento da Figure1.png aos WAVs de Normal, Still e VSD, revalidou R01–R12 e produziu evidências técnicas para R13–R17. A [matriz de requisitos](../requirements.md) registra o estado de cada um dos 23 itens. A comparação auditiva humana permanece pendente.

A auditoria independente comunicada pelo usuário encontrou 155 commits no repositório e implementação funcional nas Etapas 1–8. As principais lacunas eram o ponto de entrada dependente de NPZ, a ausência dos filtros no fluxo executado por `main.py`, a referência vertical por projeção, a dependência tipográfica, o rastreamento duplicado, a comparação exata de durações e o README desatualizado. Na abertura desta etapa, `main` e `origin/main` apontavam para `d45adc0216578c259b1c6a045950a65b1b7736c1`, com diretório limpo. A consulta autenticada ao GitHub confirmou a visibilidade privada.

Foram consultados `AGENTS.md`, a especificação oficial (pp. 1–2), a seção experimental e a Figura 1 de Tomas et al. (*Classification of Pathologic and Innocent Heart Murmur Based on Multimedia Presentations of Acoustic Heart Signals*, 2011, pp. 34–37), os slides sobre derivadas e Sobel, suavização, correlação, amostragem e aliasing, os requisitos, os dois planos e os relatórios 01–08. O curso exige correlação espacial do zero e calibração temporal. Gaussiano e Sobel são exemplos na especificação e foram solicitados explicitamente para esta integração. A escala vertical percentual e as métricas complementares foram investigadas por decisão de validação.

Os sete materiais tiveram tamanho e SHA-256 iguais ao inventário da [Etapa 1](01_project_setup.md): Figure1.png, especificação, arquivo Imagens.rar, artigo, slides, Shapes.png e testpat.1k.color2.tif. A fonte original permaneceu com 134.713 bytes, 707 × 867 pixels RGB e SHA-256 `46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b`. Foram copiados e comparados por hash 274 arquivos em `outputs/stage9_reference/`, incluindo os WAVs, séries, calibrações, quantização, filtros, máscaras e coordenadas anteriores. O manifesto local está em `manifest_sha256.json` nesse diretório.

## 2. Fluxo integrado e contratos

```mermaid
flowchart LR
    A[Figure1 PNG] --> B[Leitura e segmentação RGB]
    B --> C[Plotagem e limpeza]
    C --> D[Máscara limpa]
    C --> E[Grade e régua RGB]
    D --> F[Gaussiano e Sobel]
    F --> G[Validação estrutural]
    D --> H[Rastreamento de bandas]
    E --> I[OCR e calibração temporal]
    H --> J[Reamostragem linear a 5 kHz]
    I --> J
    G --> J
    J --> K[Ganho comum e PCM16]
    K --> L[Releitura WAV e evidências]
    L --> M[Publicação dos três resultados]
```

`main.py` interpreta `--input`, `--output` e `--font`. `src/pipeline.py` organiza as chamadas e informa a etapa da falha. `segmentation.py` retorna ROIs RGB uint8 com caixas de fim exclusivo. `preprocessing.py` mantém máscaras booleanas alinhadas à ROI inteira e uma cópia da régua. `filtering.py` devolve respostas float64 calculadas por `correlation.py`. `decimal_recognition.py` constrói hipóteses visuais e `time_calibration.py` as associa à grade em x global. `signal_extraction.py` devolve posições, bandas, ambiguidades e amostras float64. `audio_export.py` grava e verifica PCM16. `validation_figures.py` gera as figuras da própria execução. A análise posterior relê os WAVs em `audio_analysis.py` e as prévias são geradas por `audio_preview.py`.

```text
validar PNG, guardar hash e segmentar os três painéis
para cada ROI detectada em ordem vertical
    delimitar plotagem e separar camada de interesse, grade, eixos, textos e régua
    suavizar máscara limpa e verificar suporte a 0,5 e resposta de Sobel
    reconhecer rótulos na régua e verificar progressão e ajuste com a grade
    rastrear bandas da máscara limpa e mapear y para amplitude relativa
    converter x para segundos e reamostrar, guardando estimativas de borda
    gravar rasters, trajetória, série e metadados em área temporária
calcular ganho a partir do pico global dos três painéis
quantizar, gravar WAV e comparar cabeçalho e cada frame relido
renderizar figuras da execução e publicar os resultados verificados
```

Apenas a imagem e os recursos da fonte são insumos do fluxo. O código lê os próprios intermediários temporários para montar as figuras, após gerá-los. A exportação histórica que lê NPZ permanece em `reconstruct_audio` para reproduzir a Etapa 8. Antes da publicação são verificadas as três séries e a distinção dos WAVs. Em falha de processamento, a escrita temporária não substitui o conjunto anterior. A publicação rejeita outra publicação no mesmo destino e restaura os artefatos anteriores se uma troca falhar. Se a própria restauração falhar, a mensagem aponta a pasta que contém as cópias. Uma interrupção abrupta do processo durante a troca pode exigir recuperação local dos arquivos temporários.

## 3. Auditoria do código e decisões

| Arquivo e função | Achado inicial e impacto | Alteração ou decisão e verificação |
|---|---|---|
| `main.py` e `pipeline.run_pipeline` | O ponto de entrada só exportava áudio de artefatos anteriores e não demonstrava automação desde a figura. | Acrescentada uma integração que reutiliza os módulos existentes. Dois destinos vazios e um destino com NPZ, JSON e áudio obsoletos comprovam independência. |
| `correlation.correlate2d` | Conferidos quatro laços de posição e de máscara, produtos e somas float64, ordem de h preservada, zero padding e forma de saída. | Implementação preservada. Inspeção de `src/` localizou OpenCV em componentes conexos, conversão de cor e transformações de glifos. Os filtros espaciais e a suavização de modelos do OCR usam a correlação própria. |
| `filtering.gaussian_filter` e `sobel_filter` | Os filtros estavam em ensaios separados. Gaussianas mais fortes preenchiam lacunas, sobretudo no VSD. | Gaussiano 3 × 3 com σ = 0,55 seguido de Sobel na ROI integral. O fluxo exige preservação de suporte a 0,5 e gradientes presentes. A extração usa a máscara limpa. O teste integrado conta nove chamadas e verifica os coeficientes. |
| `decimal_recognition.glyph_references` e `calibrate_time_ruler` | A fonte afeta as hipóteses. A fonte substituta já disponível no Pillow podia levar a reconhecimento insuficiente. | CLI explicita a opção `--font` e informa a etapa da falha. Arial e Liberation Sans testadas no raster real. Aileron foi testada e não passou nos três painéis. Os limiares e o método de OCR foram preservados. |
| `signal_extraction.extract_waveform` e `_track_candidates` | A trajetória era calculada duas vezes para identificar observações. O comentário sugeria escolha inicial pela banda central. | A máscara de observações é calculada antes da interpolação em uma única trajetória. As bandas iniciais têm custo zero e `argmin` desempata pela primeira na ordem vertical. Oráculo sintético observou uma chamada e lacuna separada. As trajetórias oficiais coincidiram com a Etapa 7. |
| `pipeline._process_panel` e `map_pixels_to_amplitude` | A linha de maior ocupação azul não mede diretamente o zero do eixo. | Projeção da grade e ajuste percentual investigados separadamente. O zero ajustado ficou a até 0,57 px da convenção atual. Mantida a unidade relativa da Etapa 7 e documentado o efeito da alternativa. |
| `audio_export.validate_audio_signal` e `load_calibrated_audio` | Igualdade exata de float podia rejeitar durações equivalentes ao contrato. | Tolerância absoluta de 1 ps com rtol zero, 200 milhões de vezes menor que um frame de 0,2 ms. Contagem e taxa continuam exatas. O teste aceita o float adjacente a 0,5 e rejeita a diferença de um frame. |
| `README.md` | Descrevia um `main.py` que não produzia arquivos e uma suíte de 149 casos. | Reescrito com instalação, artefatos locais, parâmetros, execução, escuta, testes e limites observados. |

A correlação usa `C[y,x] = ΣᵢΣⱼ h[i,j] I[y+i−⌊m/2⌋, x+j−⌊n/2⌋]`, com intensidades externas iguais a zero. Para dimensões pares, a âncora é a segunda posição central em cada eixo par. Por exemplo, para uma máscara 2 × 2 com pesos [[1,2],[3,4]], o topo esquerdo da imagem produz quatro vezes o pixel da origem. A soma do núcleo gaussiano é unitária por construção. A função genérica de correlação aplica os pesos fornecidos diretamente. Os máximos observados de magnitude de Sobel foram 3,7523 nos três painéis. Nas respostas assinadas, Gx e Gy alcançaram aproximadamente −3,446 a +3,446 em todos eles. As respostas coincidem com as do experimento homólogo da [Etapa 6](06_spatial_filtering.md).

## 4. Execuções limpas, reprodutibilidade e tempos

```powershell
.\.venv\Scripts\python.exe main.py --input data/raw/Figure1.png --output outputs/stage9_validation/clean_a
.\.venv\Scripts\python.exe main.py --input data/raw/Figure1.png --output outputs/stage9_validation/clean_b
.\.venv\Scripts\python.exe -m tests.integrated_validation_experiments --first outputs/stage9_validation/clean_a --second outputs/stage9_validation/clean_b --reference outputs/stage9_reference --output outputs/stage9_validation/comparison.json
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m src.audio_analysis
.\.venv\Scripts\python.exe -m src.audio_preview
```

Os diretórios A e B foram criados vazios e os processos foram executados em sequência. A comparação abriu os arrays e verificou igualdade elemento a elemento, incluindo máscaras, Gaussiano, Sobel, parâmetros temporais, trajetória, amostras e PCM. Os PNGs de ROI, limpeza, remoção de grade e régua da execução A coincidem com seus equivalentes das Etapas 4–5. Máscaras, filtros e séries coincidem com os artefatos preservados das Etapas 5–7. Os WAVs A, B, da execução padrão e da Etapa 8 são iguais por byte. Os tempos de parede incluem a partida do Python e os imports. Os tempos por operação foram coletados com `perf_counter`. Houve atividade concorrente de instalação e verificação no computador, portanto os tempos não são um benchmark isolado.

| Operação (s) | Limpa A | Limpa B |
|---|---:|---:|
| Leitura, segmentação e preparação da evidência | 0,703 | 0,120 |
| Delimitação, limpeza e régua · Normal / Still / VSD | 0,049 / 0,538 / 0,075 | 0,020 / 0,050 / 0,055 |
| Gaussiano + Sobel · Normal / Still / VSD | 8,395 / 9,386 / 15,166 | 9,467 / 9,726 / 6,191 |
| OCR e calibração · Normal / Still / VSD | 11,973 / 21,687 / 14,405 | 19,323 / 8,533 / 30,671 |
| Rastreamento, amplitude, reamostragem · Normal / Still / VSD | 0,381 / 0,323 / 0,251 | 0,305 / 0,145 / 0,506 |
| Intermediários por painel · total | 1,484 | 1,520 |
| Ganho, PCM, exportação e releitura | 0,110 | 0,219 |
| Figuras de processamento e calibração | 15,038 | 15,203 |
| Publicação e arredondamento do relógio | 0,064 | 0,043 |
| **Total do pipeline** | **100,076** | **102,128** |
| Tempo de parede do processo | 105,892 | 103,841 |

O comando sem opções levou 76,638 s. A execução no clone com fonte Liberation Sans levou 53,378 s. Os totais são registros de execuções distintas. `metadata.json` guarda o tempo até a gravação do próprio arquivo, e a CLI registra o total até a publicação. O primeiro comando de automação sofreu erro de sintaxe na interpolação de uma variável do PowerShell antes de iniciar Python. As duas execuções acima usaram a sintaxe corrigida e concluíram com código zero.

## 5. Segmentação, limpeza e rastreamento

As projeções delimitam a plotagem dentro de regiões detectadas por componentes neutros e distribuição de azul. As ROIs seguiram a ordem vertical oficial. A limpeza conserva os pixels RGB selecionados e usa branco no restante. A cor é combinada com a geometria e a continuidade, pois as anotações azuis compartilham o matiz da curva. As réguas mantêm ambos os rótulos extremos. Os oráculos sintéticos das Etapas 4–5 verificam deslocamentos, interseções com grade e ambiguidades quando texto e curva se tocam.

| Painel | ROI global xyxy | Plotagem global xyxy | Pixels de traçado | Grade | Eixos | Anotações |
|---|---|---|---:|---:|---:|---:|
| Normal | (10, 5, 701, 248) | (32, 5, 701, 234) | 7.511 | 20.601 | 20.265 | 2.871 |
| Still | (10, 276, 701, 504) | (32, 276, 701, 489) | 6.276 | 18.767 | 20.700 | 2.419 |
| VSD | (9, 531, 700, 759) | (29, 533, 697, 745) | 19.083 | 17.223 | 18.082 | 3.085 |

As caixas estão em pixels, com início inclusivo e fim exclusivo. Houve zero pixel adicionado e zero pixel perdido na comparação entre a máscara original e a resposta gaussiana limiarizada em 0,5. A manutenção da máscara original permite ver oscilações próximas, sobretudo na área densa do VSD. Sobel evidencia os flancos e fornece um diagnóstico independente de estrutura orientada. Na Etapa 6, o Gaussiano 5 × 5 com σ = 1,10 preencheu 584 das 972 separações horizontais curtas da janela densa do VSD. Essa alternativa foi descartada.

| Painel | Colunas observadas / plotagem | Colunas com múltiplas bandas | Extensão na malha de áudio | Distância média / máxima ao traçado |
|---|---:|---:|---|---:|
| Normal | 668 / 669 | 1 | frame 2.499 | 0,261 / 0,500 px |
| Still | 666 / 669 | 1 | frames 2.497–2.499 | 0,270 / 0,500 px |
| VSD | 668 / 668 | 5 | frame 0 | 0,260 / 0,500 px |

Nenhuma lacuna raster interna exigiu interpolação adicional antes da reamostragem. A extensão constante foi permitida em até dois pixels horizontais e ficou marcada. A sobreposição mostra S1 e S2 nos três painéis, a sucessão de oscilações do Still e maior atividade ao longo da região central do VSD. A distância na mesma coluna só indica proximidade da trajetória escolhida ao suporte. Ela não mede a reprodução dos extremos de uma coluna espessa.

| Painel | Extremos y da máscara (px na plotagem) | Extremos y da trajetória (px) | Amplitude final antes do PCM (px) |
|---|---|---|---|
| Normal | 6 a 199 | 49,5 a 166,5 | −51,846 a +62,147 |
| Still | 59 a 165 | 62,5 a 153,5 | −46,017 a +44,169 |
| VSD | 11 a 196 | 58 a 150,5 | −45,603 a +45,075 |

Os picos estreitos do Normal e do VSD aparecem preservados no raster limpo, mas seus extremos podem se perder ao representar cada coluna por uma única mediana de faixa. O VSD reúne traços e oscilações que se fundem em certas colunas, inclusive onde a máscara de ambiguidade da limpeza está vazia. Selecionar extremos sistematicamente preservaria alguns picos à custa de escolher bordas da espessura do traço e saltos espúrios. A reconstrução mantém o método validado nos testes anteriores e explicita essa limitação.

## 6. Tempo, OCR e escala vertical

O modelo (t(x)=t_0+(x-x_0)(t_1-t_0)/(x_1-x_0)) vem das âncoras aceitas e das posições das linhas da grade. Cada hipótese precisa ter evidência visual no rótulo correspondente. O ajuste exige as extremidades, apoio de pelo menos 80% das marcas e 60% de hipóteses primárias, com mínimos definidos no módulo. Hipóteses de progressão empatadas com perdas visuais próximas são rejeitadas. O limite de resíduo corresponde a 1,5 pixel horizontal.

| Painel | Rótulos | Intervalo (s) | ms/px | Resíduo máximo / RMS (ms) |
|---|---:|---|---:|---:|
| Normal | 11 | 5,665–6,165 | 0,74936 | 0,61786 / 0,32167 |
| Still | 11 | 1,345–1,845 | 0,75116 | 0,68618 / 0,30117 |
| VSD | 11 | 1,085–1,585 | 0,74990 | 0,35235 / 0,16512 |

Os 33 números, separados em passos de 0,050 s, foram corroborados pela leitura independente usada nos testes. Esse oráculo fica na suíte de validação. A produção estima a progressão e a sua duração. A malha oficial tem 2.500 instantes por painel, de 0 a 0,4998 s, com espaçamento de 0,0002 s. O contêiner reproduz 0,500 s.

| Fonte testada no Windows | Normal / Still / VSD | Resultado |
|---|---|---|
| Arial Regular do Windows, `C:/Windows/Fonts/arial.ttf` | 11 / 11 / 11 | Os mesmos rótulos e resultados da Etapa 7. |
| Liberation Sans Regular 2.1.5, pacote Debian `fonts-liberation2_2.1.5-1_all.deb` | 11 / 11 / 11 | O extremo do Normal foi lido como `6,165`. A vírgula tem o mesmo valor numérico que o ponto. O ensaio de ponta a ponta no clone reproduziu os três hashes. |
| Aileron Regular embutida no Pillow 12.0.0, com busca de fontes do sistema desabilitada no ensaio | falha / 10 / 11 | Normal sem progressão sustentada, rótulo Still de 1,695 s sem leitura aceita, VSD completo. |

A fonte livre foi usada de arquivo local, com a licença preservada junto ao pacote extraído. SHA-256 de `LiberationSans-Regular.ttf`: `8d91388f1d3604b3b8ae0e3ee2d140e50cd6122f9214514f4aca772540a4076d`. A verificação cobre Windows, incluindo a fonte alternativa, sem extrapolar a compatibilidade a outros sistemas. [Licença SIL OFL 1.1](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE) · [Pacote Debian Bookworm](https://packages.debian.org/bookworm/fonts-liberation2) · [Documentação do Pillow 12](https://pillow.readthedocs.io/en/12.0.0/reference/ImageFont.html)

### 6.1. Investigação da escala vertical

A Figure1.png apresenta o símbolo %, as marcas +75, +50, +25, 0, −25, −50 e −75 e a indicação de normalização dos painéis. O ensaio detectou sete bandas horizontais de grade por proporção de pixels neutros visíveis, descontando as posições cobertas pela máscara azul. Agrupou linhas consecutivas, calculou centros ponderados e ajustou (y=y_0-s,p), com (p) em pontos percentuais anotados. Os valores dos rótulos nessa investigação foram conferidos visualmente. A localização y foi calculada da imagem. Nenhuma coordenada fixa ou escala pressuposta entrou na produção.

| Painel | Base atual y | Centro da linha de zero | Zero ajustado y | Diferença ajuste − base (px) | px por 25 p.p. | p.p./px | Resíduo máx. (px) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal | 119 | 119,512 | 119,145 | +0,145 | 28,518 | 0,87664 | 0,662 |
| Still | 383 | 383,505 | 382,859 | −0,141 | 26,535 | 0,94214 | 0,647 |
| VSD | 637 | 637,481 | 637,569 | +0,569 | 26,464 | 0,94467 | 0,360 |

O ensaio (p=(y_0-y)/s) produziria intervalos −45,324 a +54,607 p.p. (Normal), −43,488 a +41,481 p.p. (Still) e −42,543 a +43,118 p.p. (VSD). O RMS seria 6,929, 6,751 e 9,079 p.p. O ganho comum seria 570,048 códigos/p.p., com RMS em PCM de 3.950, 3.848 e 5.176. Mudariam 2.498, 2.493 e 2.500 códigos, respectivamente, sem saturação. Excluindo zeros, 60, 53 e 236 valores mudariam de sinal pela pequena translação da referência. O sentido da transformação continuaria positivo acima do zero. As escalas relativas dos painéis diferem em até cerca de 7,8% em p.p./px.

O ajuste é adequado para descrever a grade percentual impressa. A escala permanece relativa à normalização do artigo e não informa o ganho da gravação. A diferença entre centro da linha e ajuste fica na ordem de um pixel. Como o professor exige o mapeamento horizontal e a etapa usa o mesmo raster validado anteriormente, a versão oficial mantém a base estimada do traçado e a unidade em pixels. O contrafactual está disponível para discutir sensibilidade ao zero e à escala. As diferenças de RMS entre painéis descrevem os arquivos gerados na convenção adotada.

## 7. PCM e comparação quantitativa

Um único ganho de 500,891210595 códigos/px foi aplicado aos três sinais. Seu valor é `0,95 × 32767 / máximo global de |a|`. O pico da entrada foi 62,14653 px, o passo foi 0,0019964415 px e o limite de erro de arredondamento foi 0,0009982208 px. Cada arquivo contém cabeçalho RIFF/WAVE de 44 bytes, tipo PCM 1, mono, 5.000 Hz, 10.000 bytes/s e 5.000 bytes de dados little-endian. Foram verificadas as polaridades positiva e negativa, 2.500 frames por arquivo, total de 5.044 bytes e zero saturações e zero códigos nos limites da faixa. Os valores relidos coincidiram com os 7.500 códigos quantizados.

| Sinal | Mín. PCM | Máx. PCM | Média | Desvio padrão | RMS | Pico abs. | Energia (código²) | Centroide (Hz) | Energia >250 Hz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Normal | −25.969 | 31.129 | −43,636 | 3.959,227 | 3.959,468 | 31.129 | 39.193.465.691 | 106,864 | 1,900% |
| Still | −23.050 | 22.124 | 111,828 | 3.588,923 | 3.590,665 | 23.050 | 32.232.187.898 | 89,710 | 1,389% |
| VSD | −22.842 | 22.578 | −151,995 | 4.812,180 | 4.814,580 | 22.842 | 57.950.450.211 | 162,500 | 6,364% |

| Sinal | MAE (px) | RMSE (px) | Erro máximo (px) | SQNR (dB) |
|---|---:|---:|---:|---:|
| Normal | 0,00049917 | 0,00057772 | 0,00099820 | 82,72 |
| Still | 0,00051909 | 0,00060258 | 0,00099820 | 81,51 |
| VSD | 0,00051007 | 0,00059325 | 0,00099801 | 84,19 |

| WAV | SHA-256 da Etapa 8, das duas execuções limpas e do destino oficial | Códigos alterados |
|---|---|---:|
| normal.wav | `75358c64129564d75e6d7635cb34a44ec6d254a02a7c7a50e8b9fc3701503374` | 0 |
| still.wav | `9d39ca5f398522ecdaf18c07b8e3e7112bab684b8a4be823a1ade87f2ed6f8d2` | 0 |
| vsd.wav | `ae8e8b62d187f3903584c8b5f86a7cbe7a482fe164eb94adbc2ce4630b3535ca` | 0 |

A energia temporal é a soma de (q[n]^2) em cada bloco de 250 frames (50 ms). Normal concentra 45,18% em 100–150 ms e 49,89% em 350–400 ms. Still concentra 27,63% em 100–150 ms e 61,88% em 350–450 ms, com 5,71% em 200–250 ms. VSD distribui 73,45% entre 100–300 ms e 18,11% em 350–400 ms. O JSON e o gráfico conservam todos os blocos.

Na análise espectral, a média foi removida antes da janela Hann simétrica. A RFFT sem zeros adicionais tem bins separados por 2 Hz. A potência é (|X[k]|^2) com fator dois nos bins internos e fator um em DC e Nyquist. Centroide e frações usam a energia espectral unilateral normalizada. O limite em 250 Hz é estrito. O VSD tem centroide e fração de energia acima de 250 Hz maiores nesta reconstrução. A largura de banda original depende da gravação, da representação rasterizada e da interpolação. As métricas em códigos PCM e pixels não estimam volume acústico ou diagnóstico.

### 7.1. Análise independente assistida por IA comunicada pelo usuário

O usuário informou que submeteu os três WAVs produzidos na Etapa 9 a uma análise independente pelo ChatGPT, com reprodução dos trechos repetidos e análise temporal e espectral. Os resultados abaixo são o relato dessa análise assistida por IA, não uma avaliação auditiva humana nem uma nova escuta realizada para este relatório. Não foram fornecidos os parâmetros completos do cálculo espectral independente.

| Sinal | Caracterização informada da reprodução e da análise temporal | RMS PCM informado | Energia >250 Hz informada |
|---|---|---:|---:|
| Normal | Dois eventos sonoros principais bem definidos, com menor atividade entre eles. | 3.959,47 | 1,90% |
| Still | Dois eventos principais, com vibrações adicionais entre eles e segundo evento mais prolongado. | 3.590,67 | 1,38% |
| VSD | Atividade mais irregular, vibrante e contínua. | 4.814,58 | 6,36% |

Nessa comparação, o VSD apresentou o maior RMS e a maior fração de energia acima de 250 Hz. A análise independente informou 5.044 bytes, 2.500 amostras, 5.000 Hz, PCM de 16 bits, mono e duração de 0,500 s para cada WAV. Nesta atualização, a releitura local com `wave` da biblioteca padrão confirmou esses parâmetros e os RMS, calculados diretamente dos códigos PCM: 3.959,468, 3.590,665 e 4.814,580, respectivamente. A tabela da análise integrada acima registra 1,389% para Still; o relato independente informa 1,38%. Sem detalhes de cálculo ou arredondamento dessa análise externa, a diferença de 0,009 ponto percentual não deve ser atribuída a uma causa específica.

A gravação cardíaca original não está disponível para comparação. As diferenças descrevem os WAVs reconstruídos a partir da imagem e não constituem conclusões clínicas. A exigência de comparação da resposta audível ainda depende de escuta humana efetivamente registrada.

## 8. Escuta humana

As prévias individuais têm 2,000 s. Cada uma contém três cópias dos frames oficiais intercaladas por 250 ms de silêncio. `comparison_preview.wav` dura 7,500 s e combina Normal, Still e VSD nessa ordem, com 750 ms entre grupos. A releitura confirmou igualdade dos trechos, silêncio nos intervalos e PCM mono de 16 bits a 5.000 Hz. As três gravações oficiais mantêm 0,500 s.

```powershell
Invoke-Item .\outputs\audio_preview\comparison_preview.wav
Invoke-Item .\outputs\audio_preview\normal_preview.wav
Invoke-Item .\outputs\audio_preview\still_preview.wav
Invoke-Item .\outputs\audio_preview\vsd_preview.wav
```

O ambiente de execução não forneceu retorno sonoro para escuta humana. Nenhuma impressão auditiva foi registrada nesta etapa. Para preencher R16, registrar data, dispositivo, nome do ouvinte e volume mantido entre trechos. Em uma primeira passagem, marcar eventos mais perceptíveis. Em uma segunda, descrever a percepção entre esses eventos e a continuidade de cada sinal, indicando se uma diferença foi difícil de ouvir. Preservar a descrição mesmo se divergir da aparência das ondas.

## 9. Ambiente, qualidade e evidências

Windows 11 Home Single Language x64, build 26200, Intel Core i5-1235U, Python 3.11.0, NumPy 2.2.6, OpenCV 4.12.0.88 (API 4.12.0), Pillow 12.0.0, Matplotlib 3.10.7, Pytest 8.4.2, pip 22.3. O clone do GitHub recebeu uma venv nova e as dependências de `requirements.txt`. Os sete materiais foram instalados após verificar o ignore e reconferir os hashes. O clone não recebeu NPZ ou WAVs anteriores. A execução do CLI no clone usou `--font` com caminho absoluto para o arquivo livre local. Os logs estão em `outputs/stage9_validation/`.

Comandos usados no ambiente principal, a partir da raiz:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests main.py
.\.venv\Scripts\python.exe -m pip check
```

O ensaio isolado executou `git clone`, criou o ambiente com `python -m venv`
a partir do Python 3.11 existente, instalou com `python -m pip install -r requirements.txt`
e executou `pip check`. Antes dos anexos foi usado `pytest -q -rs`. Após
posicionar os sete materiais originais, foram executados `main.py --font`,
`Get-FileHash` para os três WAVs e `pytest -q`.

| Verificação | Coletados | Aprovados | Reprovados | Ignorados | Tempo |
|---|---:|---:|---:|---:|---:|
| Referência inicial `pytest -v` | 230 | 230 | 0 | 0 | 84,03 s |
| Final `pytest -v` | 242 | 242 | 0 | 0 | 187,54 s |
| Final `pytest -q` | 242 | 242 | 0 | 0 | 202,34 s |
| Clone sem materiais `pytest -q -rs` | 242 | 228 | 0 | 14 | 21,62 s |
| Clone com os sete materiais `pytest -q` | 242 | 241 | 0 | 1 | 211,34 s |

A suíte anterior continua aprovada no ambiente com suas referências históricas. Dez novos casos integram o raster, o destino vazio, a independência de arquivos antigos, a repetibilidade, a aplicação da correlação, a leitura dos cabeçalhos e a preservação em falhas. Dois casos adicionais verificam tolerância temporal e rastreamento único. No clone sem materiais, 13 skips exigem a Figure1 e um exige os NPZ e metadados históricos. No clone com os originais, o ensaio histórico é o único skip. `compileall -q src tests main.py` e `pip check` passaram. Os novos testes nunca gravam nos WAVs oficiais. GitHub Actions foi dispensado nesta etapa, pois a validação exigia os anexos locais e já foi executada no Windows com e sem eles.

| Evidência local em `outputs/intermediate/integrated_validation/` | Conteúdo |
|---|---|
| `original.png` e `detected_rois.png` | Cópia exata da fonte e localização dos painéis. |
| `processing_overview.png` | Original, limpeza, Sobel, sobreposição e PCM na mesma figura. 5.400 × 2.340 pixels a 300 dpi. |
| `masks_and_filters.png` e `time_calibration.png` | Camadas removidas, respostas de Gaussiano e Sobel, leitura de rótulos e resíduos. |
| `normal/`, `still/`, `vsd/` | ROI, remoção da grade, imagem limpa, régua, máscaras, filtros, trajetória, série interpolada e PCM. |
| `metadata.json` e `comparison.json` | Contratos por painel, cronometrias, comparação com etapas anteriores e escala vertical. |
| `ocr_font_comparison.json` | Ensaios de fonte, inclusive a falha com Aileron. |
| `audio_metrics.json`, `audio_metrics.csv` e `energy_comparison.png` | Cabeçalhos, hashes, comparação de ondas, distribuição temporal e espectral e quantização. |

## 10. Fundamentação e perguntas para a defesa

A resolução de origem é cerca de 0,75 ms por coluna e depende da espessura e do antialiasing do traço. A escala de aproximadamente 1.330 colunas por segundo ajuda a explicar a perda de estrutura rápida. A malha de 5.000 Hz tem Nyquist de 2.500 Hz, mas a interpolação linear não cria observações independentes. O erro entre amostras float64 e PCM é medido diretamente. A fidelidade espacial tem a máscara e a imagem como referências e é limitada pelas oclusões e pela escolha de um y por x. A fidelidade acústica à gravação original é indeterminada sem acesso à gravação.

| Pergunta | Resposta para a apresentação |
|---|---|
| Como a imagem produz três WAVs? | Segmentação e limpeza separam os traçados e as réguas. A máscara fornece y por coluna. A régua fornece segundos. As séries reamostradas vão para ganho compartilhado e PCM. |
| Por que implementar correlação à mão? | A exigência avalia laços, pesos e bordas. Os quatro laços tornam explícito cada produto. |
| Como distinguir correlação de convolução? | Correlação usa a máscara na orientação recebida. Convolução inverte os dois eixos da máscara. Máscaras simétricas podem gerar saídas iguais. |
| O que é zero padding? | Extensão da imagem com zeros para que a máscara centrada percorra inclusive as posições de borda e a saída mantenha o tamanho. |
| Como os painéis são detectados? | Componentes de estrutura neutra, geometria e presença horizontal de azul. A ordem no raster identifica Normal, Still e VSD. |
| Como remover texto azul? | Pela extensão dos componentes e sua continuidade com o traçado. Casos de contato podem exigir marcação de ambiguidade. |
| O que faz o Gaussiano? | Suaviza a máscara para diagnosticar estabilidade do suporte. Um núcleo mais amplo pode fundir separações reais. |
| O que faz o Sobel? | Responde às variações horizontais e verticais, com sinal. A magnitude mostra a intensidade da borda. |
| Como o OCR lê números pequenos? | Compara tinta observada e modelos de dígitos e separadores gerados de fonte, variando escala e fase subpixel. A grade valida progressão e extremos. |
| Como converter pixels para tempo? | Mapear x global pelas duas âncoras, verificar coerência com as demais marcas e interpolar em (n/5000). |
| Como se calcula amplitude? | Subtração de y da linha de base em pixels. O sentido positivo é para cima no gráfico. O ajuste da régua vertical mede um percentual relativo impresso. |
| Como são tratadas ambiguidades do VSD? | Bandas contíguas fornecem candidatos. O menor custo de transição entre colunas seleciona um caminho. As alternativas ficam registradas. |
| Por que 5.000 Hz? | É a frequência solicitada para a entrega. Com a duração lida de 0,500 s, são 2.500 frames. |
| Qual a diferença entre amostragem e quantização? | Amostragem escolhe instantes. Quantização mapeia amplitudes ao conjunto discreto de inteiros PCM. |
| Por que PCM16? | É a resolução exigida e oferece 65.536 códigos assinados. Usamos ganho comum com margem antes do limite. |
| Como os WAVs são verificados? | Cabeçalho, bytes de dados e tamanho são verificados. Cada código relido é comparado à quantização, com hash SHA-256. |
| Que diferenças foram observadas? | Normal mostra energia concentrada nos dois eventos. Still mostra oscilações entre eles. VSD tem energia mais distribuída e maior centroide na reconstrução. A resposta audível depende da escuta registrada. |
| Por que a reconstrução perde picos? | A linha raster desenhada tem espessura e pode atravessar muitos pixels da mesma coluna. Representá-la por uma amostra reduz detalhes. |
| Como demonstrar automação? | Executar `main.py --output` com destino vazio e mostrar os WAVs, a calibração e os intermediários gerados. |
| Qual é a limitação central? | Há uma versão rasterizada e normalizada dos traçados. A amplitude acústica, parte da estrutura temporal rápida e a gravação de origem não são recuperáveis diretamente. |

## 11. Git e encerramento

Cada linha abaixo corresponde a um commit e a um push confirmado de `main` para `origin/main`. O conjunto foi inspecionado com `git status --short`, `git diff`, leitura dos arquivos novos, `git add` com caminhos explícitos, `git diff --cached`, `git diff --cached --check`, `git commit`, `git push` e `git status`. A partir do estado inicial, os commits anteriores a este relatório foram:

| Commit | Mensagem em inglês | Caminhos versionados | Push |
|---|---|---|---|
| `432e7de560cc6f74f662329b0f0542ca18103b10` | fix: track waveform candidates only once | `src/signal_extraction.py` | OK |
| `edea7580366bdf4babbfb591b4a524629bda20bd` | docs: explain trajectory initialization and ties | `src/signal_extraction.py` | OK |
| `f86869b6b1750f692a2f58cd9447bdfc4e84cfa6` | fix: validate calibrated duration with picosecond tolerance | `src/audio_export.py` | OK |
| `d7890cd13f7ba4b139a5f3c27206e2153bb7f888` | feat: reconstruct cardiac audio from the source raster | `src/pipeline.py` | OK |
| `326222d2ba5a2c843bb284db722547821ff5d9e1` | feat: expose raster-to-WAV reconstruction from main | `main.py` | OK |
| `1bcada009162f9b04768ee2c9295188edc83eb6d` | feat: render integrated reconstruction and calibration evidence | `src/pipeline.py`, `src/validation_figures.py` | OK |
| `fa7d0d47e857749d9321a7e6e159496ebb7a4f16` | fix: protect managed output paths during publication | `src/pipeline.py` | OK |
| `0df87b59ee36b05747d545628603dc9cdcf5f35a` | feat: generate waveform listening previews without changing PCM | `src/audio_preview.py` | OK |
| `62c69bdf5f1d6ca3672fd3cbc20a9048e82935bc` | feat: measure temporal and spectral energy in verified WAVs | `src/audio_analysis.py` | OK |
| `890361556285fd5b147c422377255bee1009fd80` | test: verify clean reconstruction and reproducible PCM | `tests/test_pipeline.py` | OK |
| `60f3934c59b4c298e879852e6cfa77b13102d255` | test: preserve prior outputs on invalid input and publication failure | `tests/test_pipeline.py` | OK |
| `b16443247ab1685c7ba1848ee1bf5f6e30a6e08d` | test: distinguish duration roundoff from a frame error | `tests/test_audio_export.py` | OK |
| `acd046e0d900fbacf360664057fc2e9b5a4d55c6` | test: verify one trajectory pass and separate estimated samples | `tests/test_signal_extraction.py` | OK |
| `a917924f3a561b9c74330ed517b112f5da19a69c` | test: compare clean runs and audit the raster amplitude scale | `tests/integrated_validation_experiments.py` | OK |
| `4fab9c959f7fb5a0b0703d5c1b59c8e86dc4d1f4` | docs: document installation and integrated project execution | `README.md` | OK |
| `bb8cfa361f5e43d58ccfd0b43ab6826cbfb5830d` | docs: classify each academic requirement with integrated evidence | `docs/requirements.md` | OK |
| `f08d7b6f04cbca681f24f9a1c86d91973720db4e` | docs: record executed integrated validation criteria | `docs/validation_plan.md` | OK |
| `5d5ee76f72e0d6d15e3437391406d4d68c97f84f` | docs: explain the legacy test skip in a clean clone | `README.md` | OK |
| `ae0a0b182c9e212547f5498573cb84632a38643f` | docs: record integrated validation and listening status | `docs/implementation_plan.md` | OK |

O SHA-256 dos WAVs e os hashes dos materiais corroboram a preservação dos dados. `.gitignore` cobre originais, fontes experimentais, saídas e a cópia de referência. A escrita do relatório integra um commit próprio, identificado na confirmação final do Git. Os itens pendentes são a escuta humana de R16 e os entregáveis, confirmações administrativas e apresentação previstos após a Etapa 9.
