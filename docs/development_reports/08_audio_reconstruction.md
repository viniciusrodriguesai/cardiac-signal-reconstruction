# Relatório 08 — Reconstrução, quantização e exportação de áudio

## 1. Identificação e escopo

| Campo | Registro |
|---|---|
| Projeto | cardiac-signal-reconstruction |
| Disciplina | Introdução ao Processamento Digital de Imagens, UFPB, 2026.2 |
| Professor e prazo | Leonardo, 30/11/2026 |
| Etapa e data | 8 — Exportação dos sinais cardíacos, 27/11/2026 |
| Ambiente | Windows, PowerShell, Python 3.11.0 da `.venv`, NumPy 2.2.6, Matplotlib 3.10.7 e Pytest 8.4.2 |
| Base | `86907989f82d7e651bae9a2fd4e5a290dade1b77` em main, sincronizada com origin/main, com 132 commits |

A entrada são as três séries float64 da Etapa 7. A saída são três arquivos
RIFF/WAVE com dados PCM assinados de 16 bits. O enunciado oficial, p. 1,
§2, Requisito 2, item 4, fixa 5.000 amostras/s, 16 bits PCM e um canal (R11).
O item 5 exige a escrita automática de `normal.wav`, `still.wav` e `vsd.wav`
(R12). As 2.500 amostras e a duração de 0,500 s decorrem das réguas da
Figure1.png e da malha da Etapa 7. A margem de 5%, o arredondamento para o
par em empates, o nome dos diretórios e a releitura amostra a amostra são
decisões de implementação e critérios de validação desta etapa.
[Matriz de requisitos](../requirements.md).

Foram consultados o PDF da especificação (pp. 1–2), a Figure1.png, os
slides de PDI (pp. 124–127 sobre digitalização, discretização e passo de
quantização, p. 391 conforme a rastreabilidade anterior, pp. 405–420
sobre amostragem de senoides e aliasing), o artigo de Tomas et al.,
CONTENT 2011, p. 35, e os relatórios das Etapas 1–7. A p. 35 do artigo
descreve aquisição a 8.000 Hz em 16 bits mono. A exportação segue os
5.000 Hz da especificação do professor.
[Fontes e inventário](01_project_setup.md).
[Calibração e reamostragem](07_signal_extraction.md).

Antes das edições, os bytes e os SHA-256 dos sete itens do inventário
local foram conferidos: Figure1.png, enunciado, slides, artigo, RAR e
os dois anexos extraídos. Formato, modo e tamanho em pixels das imagens
coincidiram com o inventário. A Figure1.png tem 707 × 867 px RGB e hash
`46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b`.
O enunciado tem duas páginas e hash
`2848b4ab0560685150541dc419128b204a3ab61c3b0d2f3f0b839819af0ec1d8`.
O código da Etapa 8 usa NumPy para vetores e métricas, Matplotlib para a
figura local e `wave` da biblioteca padrão de Python para áudio.
O Pytest ocupa a suíte. Pillow 12.0.0 e OpenCV 4.12.0.88 já existiam
e pertencem às verificações dos materiais e das etapas anteriores.

## 2. Fundamentação matemática

### Amostragem e duração

A amostragem escolhe instantes e a quantização escolhe níveis de amplitude.
O PCM codifica esses níveis como inteiros independentes, na ordem temporal.
Na Etapa 7, a interpolação linear avaliou amplitudes relativas na malha
`t[n] = n / fs`. Cada passo representa `1/5000 = 0,0002 s`. Em mono,
um frame contém uma amostra. Com `N = T × fs = 0,5 × 5000 = 2500`,
o último índice é 2499, em 0,4998 s, e o trecho completo dura
`N/fs = 0,500 s`. A frequência de Nyquist dessa malha é 2.500 Hz.
A distância horizontal entre pixels na imagem equivale a cerca de
0,75 ms, portanto o detalhe disponível na curva depende do raster,
da espessura do traço e das decisões de extração.

### Amplitude, ganho e comparação entre painéis

A Etapa 7 mede `baseline_y − y` em pixels. A Figure1.png
mostra os três eixos verticais em porcentagem com marcas de 25 pontos
percentuais e a indicação de normalização em cada painel. A inspeção
visual mostra cerca de 28–29 px entre marcas no Normal e cerca de
26–27 px no Still e no VSD. Comparações diretas em pixels descrevem a
representação efetivamente extraída. Uma comparação em porcentagens
do gráfico exigiria estimar uma transformação vertical por painel.
O artigo e a imagem não fornecem uma calibração acústica comum em
unidades físicas para os três sinais.

Adotou-se `A = max(|x_i[n]|)` sobre todos os sinais e
`g = (0,95 × 32767) / A` em códigos por pixel. O ganho positivo multiplicativo
é uma normalização pelo pico global, com alvo simétrico em torno de zero.
Ganho unitário é a convenção quando todas as amostras são zero. Usar
100% do limite positivo daria um pouco mais de resolução, com margem
digital nula para o pico nominal. O alvo de 95% reserva cerca de 1.638
códigos no lado positivo e oferece um erro de arredondamento muito menor
que um pixel. Um ganho escolhido separadamente para cada painel levaria
todos os respectivos picos ao mesmo alvo, apagando sua relação no raster.
A multiplicação por um único ganho preserva diferenças e proporções em
pixels antes do arredondamento e mantém a referência zero. A quantização
pode mapear amplitudes muito próximas de zero ao mesmo código.

### Quantização e erro

Para uma amostra `x`, o inteiro é
`q = clip(round_even(g × x), −32768, 32767)`. O empate entre dois inteiros
usa o vizinho par. O clipping conta somente as amostras cujo inteiro
arredondado foi efetivamente alterado. Em PCM assinado de 16 bits,
complemento de dois oferece 65.536 níveis no intervalo de −32.768 a
+32.767. A unidade de quantização na escala original é `Δ = 1/g` px.
Reconverte-se `x̂ = q/g` e define-se `e = x̂ − x`. Sem clipping,
o arredondamento ao mais próximo implica `|e| ≤ Δ/2`, à precisão numérica.

Exemplo manual com `g = 2` códigos/px: `1,25 × 2 = 2,5` vai para 2,
logo `x̂ = 1` px e `e = −0,25` px. `−1,25 × 2 = −2,5` vai para
−2, `x̂ = −1` px e `e = +0,25` px. Proteção de faixa com `g = 1`:
32.767,5 arredonda a 32.768 e satura a 32.767. −32.768,5 arredonda a
−32.768 e já está na faixa. O código −2 vale 0xFFFE em complemento de
dois e ocupa os bytes `FE FF` no arquivo little-endian.

As médias e RMS usam `N` amostras, e o desvio padrão é populacional,
`sqrt(mean((x − mean(x))²))`. Para os erros, usam-se
`MAE = mean(|e|)`, `MSE = mean(e²)`, `RMSE = sqrt(MSE)` e
`erro máximo = max(|e|)`. `RMS(x) = sqrt(mean(x²))`. A relação
sinal-ruído de quantização é `SQNR = 20 log10(RMS(x)/RMSE)` em dB,
equivalente a `10 log10(mean(x²)/MSE)`. O JSON registra `null`
quando a relação em dB fica indefinida ou infinita por potência nula.
Essas métricas medem a passagem de float64 para PCM e de volta.
O erro de reconstrução do raster envolve a extração, a calibração e
a interpolação anteriores e exigiria uma referência apropriada para
comparação. A gravação original não está disponível.

### Contêiner WAV

O WAV RIFF vai do identificador `RIFF` e o tamanho do bloco ao
identificador `WAVE`. O bloco `fmt ` desta escrita tem 16 bytes de
parâmetros: código de formato 1 (PCM linear), 1 canal, taxa 5.000 Hz,
10.000 bytes/s, alinhamento de 2 bytes por frame e 16 bits por amostra.
O bloco `data` contém 5.000 bytes de PCM, isto é, 2.500 × 2.
O cabeçalho canônico tem 44 bytes e o total é 5.044 bytes. O tamanho
informado pelo RIFF é 5.036, pois exclui os primeiros oito bytes.
Os inteiros multibyte e os códigos PCM do arquivo são little-endian.

## 3. Implementação

1. `load_calibrated_audio` verifica a identidade do painel pelo diretório
   e pelo registro de calibração, carrega o NPZ com `allow_pickle=False`
   e identifica seus bytes por SHA-256. `validate_audio_signal` exige um
   vetor 1D float64 finito, 2.500 valores, taxa inteira de 5.000 Hz e
   duração de 0,500 s. Tempos relativos e absolutos são confrontados
   com a malha e com as âncoras, com tolerância absoluta de 10⁻¹² s
   na comparação numérica. A posição das estimativas de borda também
   deve coincidir com os metadados.
2. `compute_shared_gain` usa o maior módulo do grupo. `quantize_pcm16`
   usa float64, limita a entrada do produto a ±65.536/g quando `g > 1` e
   aplica `numpy.rint`. Uma amostra além desse limite intermediário já
   estaria fora dos limites PCM. Assim, o limite de proteção elimina
   overflow no produto e preserva o resultado da saturação final.
   A conversão para int16 ocorre depois do clipping. Vetores vazios,
   dimensões incorretas, tipos não reais, NaN, infinito e ganho inválido
   geram erro explícito.
3. `export_wav` grava via `wave` em um temporário no diretório de
   destino e substitui o WAV após fechar a gravação. A interface usa
   bytes nativos em memória para que `wave` cuide da ordem no disco.
   `validate_wav` verifica o cabeçalho canônico e comprimento exato,
   abre o arquivo com `wave` e exige igualdade integral dos códigos.
4. `compute_quantization_metrics` compara os valores na escala
   relativa. `reconstruct_audio` coordena o lote, verifica a distinção
   por hashes, escreve os NPZ per-painel, o PNG comparativo e o JSON.
   `main.py` usa o diretório local `outputs/` como ponto de entrada.

```text
ler os metadados e carregar os NPZ de Normal, Still e VSD
conferir identificação, taxa, duração, amostras, tempos e margens
calcular o maior módulo do conjunto e o ganho compartilhado
para cada série calibrada:
    calcular os códigos com arredondamento e clipping
    gravar WAV e reabrir para verificar cabeçalho e códigos
    dividir os códigos relidos pelo ganho
    medir o erro na escala relativa, guardar arrays e metadados
confirmar três WAVs distintos e gerar o comparativo
```

O áudio conserva a duração, a frequência e a sequência de cada série.
A transformação de amplitude aplica apenas ganho, arredondamento e
clipping de proteção. As estimativas de borda vieram da Etapa 7 e ficam
identificadas nas evidências locais.
