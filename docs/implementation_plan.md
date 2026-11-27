# Plano completo de desenvolvimento

As **Etapas 1–8** foram concluídas. A **Etapa 9** concluiu a validação
técnica integrada e deixou a comparação auditiva humana pendente. A **Etapa
10** depende de autorização explícita e da leitura de AGENTS.md, dos
requisitos e dos relatórios anteriores.

Os IDs R e U referem-se a [requirements.md](requirements.md). Cada etapa terá
relatório próprio em development_reports/, com comandos, teoria, resultados
reais, decisões, limitações, Git e preparação para defesa. Alterações pequenas
independentes exigem commit Conventional Commits em inglês e push imediato.

## 1. Preparação do ambiente e estrutura inicial

- **Objetivo:** obter e preservar materiais, entender exigências e criar base didática.
- **Requisitos:** R01–R23 levantados; U04–U08 aplicados à preparação.
- **Arquivos:** AGENTS.md, README.md, .gitignore, requirements.txt, main.py,
  docstrings iniciais de src/, tests/__init__.py, docs/ e .gitkeep.
- **Algoritmos previstos:** nenhum nesta etapa; somente inspeção de arquivos.
- **Teoria:** distinguir imagem, curva e sinal; conceitos de correlação e áudio.
- **Dependências:** Git/GitHub, Python 3.11, materiais e bibliotecas declaradas.
- **Verificações:** integridade, hashes, imports, compilação, AST somente docstrings,
  proteção de originais e sincronização de HEAD.
- **Conclusão:** documentação, ambiente e materiais verificados; pendências explícitas.
- **Riscos:** acesso aos anexos, diferenças de versão, datas de apresentação.
- **Entregáveis:** estrutura inicial e 01_project_setup.md; nenhum WAV.
- **Domínio da equipe:** ambiente virtual, dependências, Git e limites do escopo.

## 2. Implementação da correlação bidimensional

- **Objetivo:** implementar a operação espacial exigida, com contrato inequívoco.
- **Requisitos:** R01–R03, U01, U04.
- **Arquivos:** src/correlation.py e [relatório da Etapa 2](development_reports/02_correlation.md).
- **Algoritmo implementado:** quatro laços percorrem os pixels e a máscara na
  ordem original. Os produtos são acumulados em float64 sobre a extensão por zeros.
- **Teoria:** produto interno de Frobenius, soma dupla, âncora, linearidade, bordas,
  diferença entre correlação e convolução; S pp. 191–199, 273–294.
- **Dependências:** Etapa 1; NumPy para representar arrays e tipos, sem correlator pronto.
- **Verificações executadas:** oito comparações com oráculos manuais, conservação
  das entradas e checagens de chamadas válidas e inválidas no ambiente virtual.
- **Conclusão:** contrato 2D, âncora par e comportamento numérico documentados.
  Dimensões, orientação, bordas e máscaras pares e retangulares verificadas
  preliminarmente. A etapa seguinte concluiu a validação formal e os ensaios com anexos.
- **Riscos:** off-by-one, overflow de uint8, tipo inadequado e bordas assimétricas.
- **Entregáveis:** função e relatório com exemplo calculado à mão e custo O(HWmn).
- **Domínio:** índices de arrays, laços, padding e acumulação em ponto flutuante.

## 3. Testes unitários e validação experimental da correlação

- **Estado:** concluída. R01–R04 atendidos.
- **Objetivo:** comprovar propriedades e casos de borda sem depender de filtro pronto.
- **Requisitos:** R01–R04.
- **Arquivos:** `tests/test_correlation.py`, `tests/correlation_experiments.py` e
  [Relatório 03](development_reports/03_correlation_tests.md).
- **Método:** casos parametrizados, oráculos manuais e verificações por amostragem
  independente nas imagens. A conversão RGB → cinza usa Pillow.
- **Teoria:** identidade, máscara zero, linearidade, bordas e precisão.
- **Dependências usadas:** Pytest, NumPy, Pillow e Matplotlib da Etapa 1.
- **Testes executados:** 57 casos passaram tanto com `pytest -v` quanto
  com `pytest -q`. Foram 14 ensaios completos com os dois anexos íntegros.
- **Entregáveis:** suíte, executor experimental, relatório e 14 pares PNG/NPY
  com métricas em `outputs/intermediate/correlation_tests/` local.
- **Domínio:** regressão, assertions, oráculos independentes e leitura de falhas.

## 4. Segmentação automática dos gráficos

- **Estado:** concluída. R05 atendido na Figure1.png.
- **Objetivo:** localizar as três áreas úteis e associá-las às classes corretas.
- **Requisitos:** R05 e U03. As réguas foram preservadas como insumo para R09,
  cuja execução continua prevista para a etapa de extração e calibração.
- **Arquivos:** src/segmentation.py, tests/test_segmentation.py,
  tests/segmentation_experiments.py, intermediários locais e
  [Relatório 04](development_reports/04_segmentation.md).
- **Método:** limiarização RGB, componentes conexos de oito vizinhos e
  verificação da presença de azul por coluna. As projeções globais apoiam o diagnóstico.
- **Teoria:** ROI, conectividade, projeção, caixas delimitadoras e coordenadas locais/globais.
- **Dependências:** Figure1.png oficial, NumPy e OpenCV; Pillow e Matplotlib
  para as verificações locais.
- **Testes executados:** 21 de segmentação e 57 de correlação aprovados.
  Incluem oráculos sintéticos, caixas de referência, margens e resolução.
- **Resultado:** três caixas disjuntas em ordem Normal, Still e VSD, com
  IoU 1,000 e pixels preservados. As réguas temporais foram inspecionadas.
- **Limite observado:** interpolação pode conectar texto próximo às bordas;
  em cópias redimensionadas de ±10% o erro máximo foi de 6 pixels.
- **Entregáveis:** segmentação automática, nove intermediários locais e relatório.
- **Domínio:** diferença entre inspecionar manualmente e automatizar a decisão final.

## 5. Remoção de grades, textos e eixos

- **Estado:** concluída para os três painéis da Figure1.png. R06 e R07 verificados.
- **Objetivo:** preservar os traçados na representação RGB limpa e manter o
  contexto que a calibração temporal usará.
- **Arquivos:** `src/preprocessing.py`, `tests/test_preprocessing.py`,
  `tests/preprocessing_experiments.py` e o
  [Relatório 05](development_reports/05_graphical_elements_removal.md).
- **Método:** projetar neutros para encontrar a área e a grade, manter o azul
  nos cruzamentos e selecionar componentes por extensão e continuidade.
- **Teoria:** RGB, HSV, limiares, projeções, conectividade e operações binárias.
- **Verificação:** 25 casos novos e 78 anteriores passaram. Nos painéis
  oficiais, a cobertura ficou entre 99,55% e 100% e não houve lacuna interna.
  O sintético sem contato preservou todos os 674 pixels de referência.
- **Limite:** texto e sinal unidos pela mesma cor podem permanecer juntos
  para preservar a curva. Apoiamos a revisão com uma máscara de incerteza.
- **Entregáveis:** RGB limpo, máscaras, ROI, régua, coordenadas e intermediários
  locais para R15. A calibração permanece na Etapa 7.
- **Domínio:** explicar a separação fotométrica da grade, a seleção geométrica
  de anotações e a diferença entre cobertura e fidelidade por pixel.

## 6. Filtragem espacial

- **Objetivo:** aplicar suavização/detecção de estrutura com a correlação do grupo.
- **Requisitos:** R08, R14–R15.
- **Arquivos:** src/filtering.py, tests/test_filtering.py,
  tests/filtering_experiments.py e 06_spatial_filtering.md.
- **Método aplicado:** filtrar a máscara limpa com quatro Gaussianas
  (3 × 3 e 5 × 5) e aplicar Sobel diretamente e após cada suavização.
  Todas as aplicações usaram `correlate2d` com saída do tamanho da ROI.
- **Teoria:** Gaussiana 2D, soma unitária para suavização, derivadas discretas,
  soma zero de máscaras diferenciais, norma do gradiente; S pp. 201–205, 223–230.
- **Dependências:** correlação validada; imagens das Etapas 4–5.
- **Testes executados:** 46 novos e 103 anteriores, com 149 aprovações.
- **Conclusão:** R08 verificado em Normal, Still e VSD. O suporte 5 × 5
  preencheu separações entre trechos próximos, sobretudo no VSD.
- **Insumos para a Etapa 7:** máscara limpa e régua RGB com as caixas
  originais. Manter as Gaussianas e o Sobel como informação auxiliar.
  No VSD denso, consultar a máscara e o Sobel direto antes de qualquer
  mapa suavizado. No Normal, 3 × 3 com sigma de 0,55 px é o mapa gaussiano
  auxiliar de menor alteração. No Still, usar a mesma variante apenas
  para comparação, com atenção ao trecho SM.
- **Entregáveis:** filtros, testes, comparações locais e
  [relatório da Etapa 6](development_reports/06_spatial_filtering.md).
- **Domínio:** diferenças entre curva, borda da curva e resposta de um filtro.

## 7. Extração e amostragem das curvas

- **Estado:** concluída. Cada painel oficial tem 11 marcas temporais aceitas,
  duração de 0,500 s e 2.500 amostras float64 a 5.000 Hz.
- **Objetivo:** transformar pixels em amplitude e tempo para cada classe.
- **Requisitos:** R09–R10, U07.
- **Arquivos:** `src/signal_extraction.py`, `src/decimal_recognition.py`,
  `src/time_calibration.py`, `tests/test_signal_extraction.py`,
  `tests/test_time_calibration.py` e `tests/time_calibration_experiments.py`.
- **Método:** centros de faixas por coluna e caminho por continuidade.
  Projeções da régua orientam a comparação com modelos de glifos. A projeção
  da grade localiza marcadores, e múltiplas leituras validam a escala.
  Interpolação linear preserva a unidade de amplitude e a extensão constante
  nas extremidades é explícita, limitada a dois pixels e marcada por amostra.
- **Teoria:** y cresce para baixo na imagem; mapear a(y)=k(y0−y), t(x)=t0+α(x−x0);
  amostragem uniforme, interpolação e aliasing; S pp. 124–127, 391, 405–420.
- **Dependências:** curvas limpas e marcações temporais preservadas para calibração.
- **Testes:** oráculos espaciais e temporais, OCR de decimais arbitrários,
  rejeição de grade ou OCR inconsistentes, validação oficial dos três painéis
  e checagem da duração, malha uniforme, finitude e amplitudes.
- **Riscos:** VSD denso, máximos verticais quase sobrepostos, perda de ciclos por pixel.
- **Entregáveis:** séries em `outputs/waveforms/`, gráficos e metadados em
  `outputs/intermediate/time_calibration/` e
  [relatório da Etapa 7](development_reports/07_signal_extraction.md).
- **Domínio:** amplitude normalizada versus unidade física, duração e resolução efetiva.

## 8. Reconstrução e exportação dos áudios

- **Objetivo:** produzir automaticamente os três WAVs conforme o formato exigido.
- **Requisitos:** R11–R12 verificados nos três arquivos. R17 tem como insumo
  os WAVs já gerados e depende da entrega acadêmica.
- **Arquivos:** src/audio_export.py, main.py, tests/test_audio_export.py,
  outputs/audio/ local, 08_audio_reconstruction.md.
- **Método executado:** conferir identidade, taxa, duração e malha dos NPZ.
  Usar ganho compartilhado de 95% do limite positivo sobre o maior módulo,
  arredondar ao inteiro mais próximo com empates para o par, limitar à faixa
  de int16 e escrever o WAV pelo módulo padrão wave.
- **Teoria:** PCM, níveis de quantização, faixa −32768 a 32767, bytes little-endian,
  frequência de amostragem, contagem de frames e duração do contêiner.
- **Dependências:** Etapa 7; NumPy e wave; wave não entra em requirements.txt.
- **Validação executada:** formatos RIFF/PCM e 7.500 códigos relidos exatamente.
  Os testes cobrem silêncio, ganhos, limites, saturação, ordem dos bytes,
  corrupção e concordância com o oráculo escalar dos três painéis.
- **Conclusão:** `main.py` produziu normal.wav, still.wav e vsd.wav, cada um
  com 5.044 bytes, 2.500 frames, 5.000 Hz, 16 bits mono e 0,500 s.
- **Riscos:** normalização que altera comparação entre classes, clipping e áudio vazio.
- **Entregáveis:** WAVs em `outputs/audio/`, evidências em
  `outputs/intermediate/audio_export/`, testes e
  [relatório da Etapa 8](development_reports/08_audio_reconstruction.md).
- **Domínio:** 16 bits não significam fidelidade equivalente à gravação original.

## 9. Validação integrada e análise comparativa

- **Estado:** pipeline validado desde a Figure1.png em duas execuções limpas
  e em um clone Windows com venv nova. Os 242 testes passaram no ambiente
  principal. Há prévias de escuta com PCM verificado e roteiro para a equipe.
- **Evidências:** [Relatório 09](development_reports/09_integrated_validation.md)
  e `outputs/intermediate/integrated_validation/`.

- **Objetivo:** verificar todos os requisitos no fluxo completo e comparar resultados.
- **Requisitos:** R01–R17, sobretudo R15–R16.
- **Arquivos:** main.py, testes integrados, documentação de execução,
  outputs/ local, 09_integrated_validation.md.
- **Algoritmos previstos:** orquestração determinística e métricas de alinhamento
  curva–imagem; análise de formas de onda e escuta documentada.
- **Teoria:** erro de pixel, cobertura, incerteza temporal, reprodutibilidade e validade
  de uma comparação sem sinal original para ground truth acústico.
- **Dependências:** todas as etapas funcionais e materiais intactos.
- **Testes:** execução do zero em ambiente limpo, três áudios não vazios, estabilidade
  de saída, rastreio dos intermediários, suíte completa e checagem de requisitos.
- **Conclusão:** evidências reais para cada requisito e falhas explicitadas; nenhum
  diagnóstico médico ou alegação de recuperação acústica perfeita.
- **Riscos:** métricas escolhidas após observar resultados, avaliação só visual subjetiva.
- **Entregáveis:** pacote reproduzível local, tabelas/figuras autorizadas e relatório.
- **Domínio:** medir o que a imagem permite, distinguir plausibilidade e fidelidade.

## 10. Relatório acadêmico final e apresentação

- **Objetivo:** consolidar a entrega científica, imprimir e preparar defesa coletiva.
- **Requisitos:** R13–R23, U08.
- **Arquivos:** 10_final_report.md, fonte do relatório acadêmico e PDF imprimível
  em destino a definir; não publicar originais/intermediários sem autorização.
- **Algoritmos previstos:** nenhum novo; consolidar métodos já implementados.
- **Teoria:** redação científica, referências verificadas, limites dos experimentos.
- **Dependências:** validação integrada e confirmação de agenda/canal de entrega.
- **Verificações:** PDF renderizado e revisado, legibilidade impressa, citações,
  comandos reproduzíveis e três WAVs; ensaio da apresentação com todos.
- **Conclusão:** introdução, contexto, teoria, objetivos, materiais e métodos,
  resultados, discussão, conclusão e referências; intermediários, comparação de
  ondas e análise auditiva; entrega no prazo definido e relatório impresso.
- **Riscos:** data/horário não confirmado, imagens ilegíveis e divergência entre texto/código.
- **Entregáveis:** código, três áudios, PDF, impresso e apresentação.
- **Domínio:** cada integrante explica todos os módulos, decisões matemáticas,
  testes, limitações e contribuições, sem depender apenas de sua própria parte.

## Pontos de decisão antes da implementação

1. Definir escala de amplitude e malha temporal com atenção a N/fs e (N−1)/fs.
2. Definir critérios quantitativos antes de avaliar resultados de segmentação e curvas.
3. Confirmar data e horário da apresentação mantendo o prazo oficial registrado.

Nenhuma dessas decisões autoriza a execução das etapas futuras nesta sessão.
