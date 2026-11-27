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

## 4. Resultados medidos

### Entradas e tempo

O confronto direto dos três NPZ com os metadados confirmou 11 rótulos
aceitos e crescentes por painel, em intervalos de 0,050 s, totalizando
33 rótulos. Cada NPZ contém um vetor de amplitude de forma `(2500,)`
e tipo `float64`, zero NaN e zero infinito. Os tempos relativos são
`n/5000`, os absolutos somam o início calibrado e as máscaras coincidem
com os índices de extensão da Etapa 7.

| Sinal | Intervalo calibrado (s) | Índices com extensão de borda |
|---|---|---|
| Normal | 5,665–6,165 | 2499 |
| Still | 1,345–1,845 | 2497, 2498, 2499 |
| VSD | 1,085–1,585 | 0 |

Os NPZ originais foram lidos sem alteração. Seus hashes foram medidos
antes da implementação, comparados com o JSON da conversão e conferidos
novamente após repetir a exportação.

| Sinal | SHA-256 de `resampled_5000hz.npz` |
|---|---|
| Normal | `49dbd80e3ab7d1e09f445074fc1f9c7d3a879eade51bea24c83c2b3f54e6937c` |
| Still | `24946b864e5f045e746cd81d36e6c96536dcbd6f9bc64ae9c8ad32b35b21b504` |
| VSD | `8e58cdf133a648c48d01c212531c40d03dfbf6880e377db51c3906a14999bedb` |

### Ganho, estatísticas e erro

O pico global foi **62,1465287103 px**, no Normal. O ganho calculado
foi **500,8912105951 códigos/px** e o alvo antes do arredondamento,
31.128,65 códigos. O passo foi **0,0019964415004 px** e seu semipasso
foi **0,0009982207502 px**. O pico de código resultante foi 31.129.

| Sinal | Série | Mínimo (px) | Máximo (px) | Média (px) | Desvio (px) | RMS (px) |
|---|---|---:|---:|---:|---:|---:|
| Normal | Entrada | −51,845919 | 62,146529 | −0,087118 | 7,904367 | 7,904847 |
| Normal | WAV reconvertido | −51,845589 | 62,147227 | −0,087116 | 7,904366 | 7,904846 |
| Still | Entrada | −46,017333 | 44,169372 | 0,223211 | 7,165075 | 7,168551 |
| Still | WAV reconvertido | −46,017977 | 44,169272 | 0,223258 | 7,165075 | 7,168553 |
| VSD | Entrada | −45,602997 | 45,075277 | −0,303434 | 9,607230 | 9,612021 |
| VSD | WAV reconvertido | −45,602717 | 45,075656 | −0,303449 | 9,607236 | 9,612027 |

| Sinal | Códigos PCM mín.–máx. | MAE (px) | MSE (px²) | RMSE (px) | Erro máx. (px) | SQNR (dB) | Saturadas |
|---|---|---:|---:|---:|---:|---:|---:|
| Normal | −25.969 a 31.129 | 0,000499166 | 3,337655 × 10⁻⁷ | 0,000577724 | 0,000998203 | 82,723 | 0 |
| Still | −23.050 a 22.124 | 0,000519090 | 3,630983 × 10⁻⁷ | 0,000602576 | 0,000998204 | 81,508 | 0 |
| VSD | −22.842 a 22.578 | 0,000510071 | 3,519479 × 10⁻⁷ | 0,000593252 | 0,000998005 | 84,192 | 0 |

### Análise por sinal

As janelas abaixo foram escolhidas visualmente sobre a Figure1.png e
o comparativo, apenas para análise. Um extremo local estrito é uma
mudança de sinal entre as duas diferenças de amostras adjacentes,
sem platôs. A medição verifica o comportamento do traçado já extraído.

| Sinal e janela relativa | Extremos estritos antes e depois, nos mesmos índices | Faixa antes → depois (px) |
|---|---:|---|
| Normal, S1, 90–170 ms | 15 | [−33,433371; 62,146529] → [−33,432409; 62,147227] |
| Normal, S2, 360–420 ms | 12 | [−51,845919; 52,928312] → [−51,845589; 52,927661] |
| Still, SM, 180–240 ms | 15 | [−11,285801; 11,942738] → [−11,285884; 11,942713] |
| VSD, região densa, 120–320 ms | 67 | [−45,602997; 45,075277] → [−45,602717; 45,075656] |

- **Normal.** S1 e S2 preservaram os extremos locais nas janelas.
  Nos primeiros 90 ms, a média de referência mudou de 0,014978 para
  0,015018 px. Os 55 zeros exatos continuaram zero. Os extremos
  globais ficaram nos mesmos índices 1944 e 652 (mínimo e máximo).
- **Still.** As oscilações na região SM mantiveram os 15 extremos.
  O RMS continua inferior ao dos outros dois sinais na unidade do
  raster. Os 57 zeros exatos e os índices dos extremos globais
  (1948 e 1967) foram preservados.
- **VSD.** As oscilações densas, inclusive os extremos globais
  (índices 634 e 1219), foram preservadas. Os 87 zeros exatos
  continuaram zero. A maior variação entre amostras atribuível à
  quantização foi de 0,001941 px, abaixo de um passo.

Nenhum dos três sinais sofreu inversão de polaridade ou mapeamento
de amplitude originalmente não nula a zero. Os maiores valores de
`|e[n] − e[n−1]|` em Normal, Still e VSD foram 0,001886,
0,001928 e 0,001941 px, respectivamente. Esse limite mede a alteração
dos saltos entre amostras pela quantização. O tempo de todos os frames
e a quantidade de amostras mantiveram-se exatamente iguais.

### Cabeçalhos, arquivos e evidências

Cada arquivo foi reaberto com `wave`: RIFF/WAVE, código PCM 1, `NONE`,
little-endian, um canal, 2 bytes por amostra, 5.000 Hz, 2.500 frames,
0,500 s, 44 bytes de cabeçalho, 5.000 bytes de dados e **5.044 bytes**
no total. A releitura confirmou todos os 7.500 códigos, sem frames
extras. Uma verificação separada interpretou o cabeçalho com `struct`
e os bytes PCM como `<i2`, conferindo os códigos nos NPZ de evidência.
Os hashes dos WAVs são distintos e se repetiram após nova exportação.

| Arquivo local | SHA-256 |
|---|---|
| `outputs/audio/normal.wav` | `75358c64129564d75e6d7635cb34a44ec6d254a02a7c7a50e8b9fc3701503374` |
| `outputs/audio/still.wav` | `9d39ca5f398522ecdaf18c07b8e3e7112bab684b8a4be823a1ade87f2ed6f8d2` |
| `outputs/audio/vsd.wav` | `ae8e8b62d187f3903584c8b5f86a7cbe7a482fe164eb94adbc2ce4630b3535ca` |

O diretório `outputs/intermediate/audio_export/` reúne
`normal/samples.npz`, `still/samples.npz` e `vsd/samples.npz`,
com os tempos, amplitudes de entrada, margens, códigos quantizados,
códigos relidos, amplitudes reconvertidas e erros por amostra.
`waveform_comparison.png` apresenta as formas de onda em eixos
comuns, os erros em milésimos de pixel e os histogramas com contagens
em escala logarítmica. A imagem de 2.100 × 1.200 px foi decodificada
e inspecionada visualmente. `audio_export_metadata.json` preserva o
ganho, o passo, a proveniência, o cabeçalho e as métricas completas.
Os hashes dos insumos e dos WAVs permaneceram iguais em nova execução.
O JSON inclui tempos de execução e pode variar entre rodadas.

Na última execução de `main.py`, o processamento levou 5,600 s até a
preparação do JSON. O gráfico respondeu por 5,500 s. Escrita, releitura
e evidência numérica por painel levaram 23,7 ms (Normal), 17,8 ms
(Still) e 20,1 ms (VSD), medidos pelo relógio monotônico.

## 5. Validação executada e limitações

| Comando | Coletados | Aprovados | Reprovados | Ignorados | Tempo do Pytest |
|---|---:|---:|---:|---:|---:|
| `python -m pytest -q` antes de editar | 174 | 174 | 0 | 0 | 52,44 s |
| `python -m pytest -q tests/test_audio_export.py` | 56 | 56 | 0 | 0 | 10,49 s |
| `python -m pytest -v` final | 230 | 230 | 0 | 0 | 77,70 s |
| `python -m pytest -q` final | 230 | 230 | 0 | 0 | 90,57 s |

Os 56 novos casos incluem 29 de quantização e entradas, 17 de escrita,
releitura e corrupção WAV, três de métricas, seis de inconsistência
dos metadados e um ensaio oficial dos três painéis. O teste oficial
compara a totalidade do payload com um oráculo em Python escalar,
usando `round` e `struct.pack("<2500h", ...)`. Foram testados
separadamente os bytes de −32.768, −256, −1, 0, 258 e 32.767,
além de truncamento, bytes extras e alterações no cabeçalho e no
payload. O caso de overflow lança erro se NumPy detectar overflow,
enquanto a função deve retornar os limites válidos e duas saturações.
Nenhuma regressão foi encontrada. Os testes oficiais exigem as
evidências locais das etapas anteriores e sinalizam ausência em
clones sem esses materiais.

Comandos na raiz, no PowerShell:

```powershell
pdftotext -layout docs/references/Especificacao_do_Trabalho_Pratico.pdf -
pdftotext -f 124 -l 127 -layout docs/references/PDI2026.2.pdf -
pdftotext -f 391 -l 391 -layout docs/references/PDI2026.2.pdf -
pdftotext -f 405 -l 420 -layout docs/references/PDI2026.2.pdf -
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_audio_export.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q main.py src tests
.\.venv\Scripts\python.exe -m pip check
```

A compilação terminou com código zero e `pip check` informou
`No broken requirements found.`. Os arquivos foram decodificados
integralmente por Python. A primeira tentativa de acionar o áudio
no Windows usou `winsound.SND_SYNC`, constante ausente nessa versão.
O modo padrão de `winsound.PlaySound` já é síncrono. Com
`SND_FILENAME | SND_NODEFAULT` as três chamadas retornaram sem erros.
O comando equivalente com `System.Media.SoundPlayer` do README
também executou os três arquivos. A sessão remota não forneceu retorno
sonoro para escuta. A análise auditiva e a validação de ponta a ponta
permanecem na Etapa 9.
[Comando de reprodução](../../README.md#gerar-e-reproduzir-os-wavs).

A reconstrução conserva a série da Etapa 7 e sua unidade relativa.
A digitalização da figura limita a separação de picos próximos,
a localização de transições mais rápidas que a resolução horizontal
e a estimação em cruzamentos ou linhas espessas. Qualidade de reprodução,
pressão sonora e fidelidade acústica à gravação original exigiriam
observações e uma referência que não fazem parte dos dados locais.
R11 e R12 foram verificados nos três arquivos. R16 tem evidência
da forma de onda e R17 tem os áudios locais prontos para a entrega.

## 6. Preparação para apresentação

| Pergunta | Resposta |
|---|---|
| O que é WAV? | Um contêiner que descreve os dados de áudio. Neste projeto, RIFF organiza os blocos de formato e de amostras. |
| O que é PCM? | Modulação por código de pulsos. Na variante linear, registra-se cada amplitude quantizada com um código inteiro proporcional ao nível. |
| Por que usar 16 bits? | É a resolução exigida pelo enunciado. Os códigos assinados sustentam as duas polaridades e o zero. |
| Quantos níveis cabem em 16 bits? | 2¹⁶ = 65.536. Com sinal em complemento de dois, vão de −32.768 a 32.767. |
| Por que 5.000 Hz? | É a especificação do professor. Cada frame ocupa 0,2 ms de tempo. |
| Quantas amostras há por arquivo? | 2.500 amostras ou frames, pois o áudio é mono. |
| Por que 0,500 s? | As duas âncoras de cada régua distam 0,500 s. Em 5.000 Hz isso corresponde a 2.500 frames, com o último começando em 0,4998 s. |
| O que distingue amostragem e quantização? | A amostragem seleciona instantes. A quantização aproxima suas amplitudes por níveis discretos. |
| O que é o erro de quantização? | A amplitude reconvertida menos a amplitude float64, na mesma escala. Sem clipping, o módulo fica até meio passo. |
| O que é saturação? | Reduzir um código arredondado fora do intervalo para a extremidade representável mais próxima. Nenhum dos 7.500 códigos oficiais precisou disso. |
| Por que um ganho compartilhado? | Porque mantém a mesma conversão de pixels para códigos em todos os painéis e, antes do arredondamento, preserva as proporções dos dados extraídos. |
| Como a ordem de bytes é verificada? | Lendo a representação binária. Por exemplo, 258 = 0x0102 é gravado como 02 01 e −1 = 0xFFFF como FF FF. |
| Como verificar o WAV? | Reabrir, conferir tipo PCM, cabeçalho, tamanho, taxa, canais, largura, frames e comparar cada código relido com os códigos esperados. |
| Por que o áudio difere da gravação original? | A fonte disponível é uma representação rasterizada de traçados normalizados. O método usa apenas o que a imagem e as estimativas de extração fornecem. |
| O que o raster perde? | Detalhes temporais entre colunas, amplitudes entre linhas, extremos encobertos, fase fina e informação acústica fora da parte desenhada. A interpolação estima pontos intermediários. |
| O que a SQNR prova? | Quantifica a diferença introduzida pela conversão de uma série dada em códigos. A fidelidade à aquisição cardíaca exigiria a gravação original. |

## 7. Histórico do Git e encerramento

A Etapa 8 partiu de main em `86907989f82d7e651bae9a2fd4e5a290dade1b77`.
Antes das alterações, `git status`, `git remote -v`, `git branch -vv`,
`git log` e `git ls-remote --heads origin` confirmaram a árvore limpa,
o upstream origin/main e o mesmo HEAD local e remoto.
`gh repo view --json nameWithOwner,visibility` confirmou o repositório
`viniciusrodriguesai/cardiac-signal-reconstruction` com visibilidade
`PRIVATE`. O mesmo foi verificado antes deste último commit.

Em cada alteração independente, executaram-se a verificação pertinente
e os comandos abaixo, com caminho específico, mensagem em inglês e
push normal para o upstream. Arquivos novos foram lidos integralmente.

```text
git status --short
git diff
git add -- <arquivo específico>
git diff --cached
git diff --cached --check
git commit -m "<mensagem Conventional Commit>"
git push
git status
```

Os 22 commits anteriores a este registro foram enviados com sucesso,
um push por commit. O remoto já apontava para `cf11ac3` após o 22º.
O hash do commit que grava este histórico e o resultado do último push
serão informados no encerramento, conforme o AGENTS.md.

| Commit | Mensagem | Arquivo | Alteração ou verificação | Push |
|---|---|---|---|---|
+| `bf152815bd3d3ce9c09cc992a855d7d3c33e3f2e` | `feat: validate calibrated audio input` | `src/audio_export.py` | Validação do contrato do vetor calibrado | Confirmado |
| `d8f77060e3d1d85c99065823ac3cebc3ab660865` | `feat: compute a shared PCM amplitude gain` | `src/audio_export.py` | Ganho pelo pico global e convenção para silêncio | Confirmado |
| `8fcd577b2f3519df3a8246d675ca668c622f0b6c` | `feat: quantize signed PCM16 without overflow` | `src/audio_export.py` | PCM assinado com empate par e proteção de overflow | Confirmado |
| `45723397084328f012df0ad65da2fb4284ce5ff8` | `feat: write mono PCM16 WAV files` | `src/audio_export.py` | Escrita mono com wave e publicação após fechamento | Confirmado |
| `ad14b9fcfd7e78883b70d478b439124ef908a1c5` | `feat: validate WAV headers and decoded samples` | `src/audio_export.py` | Releitura de cabeçalho e comparação amostra a amostra | Confirmado |
| `5346e852e68e29db6ed9517e07fbddab579983b1` | `feat: measure quantization error in relative units` | `src/audio_export.py` | Métricas na unidade relativa, com oráculo manual | Confirmado |
| `a8a9fcea96156c05e1237908636e6d38169f21c2` | `feat: verify Stage 7 time grids during audio loading` | `src/audio_export.py` | Carga dos três NPZ com confronto da malha temporal | Confirmado |
| `d1ffbd19d7b5fae436bcd389dd78165246515551` | `feat: export the three calibrated cardiac WAV files` | `src/audio_export.py` | Exportação dos três WAVs e dados numéricos locais | Confirmado |
| `925811ec27210dc36ce58c9a86e6ceabb106f804` | `feat: plot waveforms and quantization diagnostics` | `src/audio_export.py` | Comparativo de ondas, erro e distribuição verificado | Confirmado |
| `d8fec3b4e6999250eee09c4199007005058a9aa1` | `feat: run cardiac audio export from the project entry point` | `main.py` | Ponto de entrada executado com as três séries locais | Confirmado |
| `1907e12ad2990f549911abbbd4900bc22d80003a` | `test: verify signed quantization and shared gain` | `tests/test_audio_export.py` | Oráculos de quantização e escala, 29 casos | Confirmado |
| `d32eaa5aecfb6a31b6e8e538d00b539cac605f6c` | `test: verify WAV round trip and reject corrupted files` | `tests/test_audio_export.py` | Cabeçalho, corrupção e payload, 46 casos acumulados | Confirmado |
| `7c58da3e054b017c2bb0969d6e6007e9c7ade5b0` | `test: verify quantization error statistics by hand` | `tests/test_audio_export.py` | Métricas e potências, 49 casos acumulados | Confirmado |
| `b3df316067e86b108f59111eb93bd21ab968a1c5` | `test: reject audio inputs with inconsistent time metadata` | `tests/test_audio_export.py` | NPZ e inconsistências temporais, 55 casos acumulados | Confirmado |
| `1c2a73aa26c36e5f086419952f01db63fa600abd` | `test: verify the three official cardiac WAV files` | `tests/test_audio_export.py` | Comparação escalar dos três WAVs, 56 casos acumulados | Confirmado |
| `25838ffde1601e2a41f49dc6982f4b3fe51c212a` | `docs: explain how to generate and play the cardiac WAV files` | `README.md` | Comandos de geração, caminhos e reprodução no Windows | Confirmado |
| `59f4aea7cefac6fbe11a50f63ebb1fe60d4e821c` | `docs: record verified audio export requirements` | `docs/requirements.md` | Rastreabilidade oficial, R11–R12 verificados | Confirmado |
| `c51c0ac7eb361d6db19154855b1b71d0abe96ebc` | `docs: mark the audio reconstruction stage complete` | `docs/implementation_plan.md` | Entregáveis de áudio e estado da etapa | Confirmado |
| `1700b81aeb333fb6e14e9f7e4adf1407b1aa5a2d` | `docs: record audio acceptance and regression test results` | `docs/validation_plan.md` | Resultados de aceitação e regressões | Confirmado |
| `2a8ca16357c3e72206865f0a1c73fdac8a08a904` | `docs: explain the cardiac PCM reconstruction methodology` | `docs/development_reports/08_audio_reconstruction.md` | Fundamentos, critérios e procedimento do relatório | Confirmado |
| `155a1d08a5fe84ffaf840c9d92afb818faedd255` | `docs: record measured cardiac audio reconstruction results` | `docs/development_reports/08_audio_reconstruction.md` | Medições, execução e limitações documentadas | Confirmado |
| `cf11ac357d101e3f3c8b2ae5b0b3a6f41bea7465` | `docs: add PCM and WAV presentation questions` | `docs/development_reports/08_audio_reconstruction.md` | Perguntas e respostas para defesa | Confirmado |

`git check-ignore -v` confirmou que os originais, os três WAVs,
os arquivos NPZ de evidência, o gráfico e os metadados correspondem a
regras existentes do `.gitignore`. `git ls-files outputs docs/references data`
retornou apenas os marcadores `.gitkeep` nessas pastas.

A Etapa 8 entrega os três WAVs e as evidências de integridade,
desempenho e erro de quantização. Para a Etapa 9 ficam a reexecução
integrada desde a imagem, a avaliação de fidelidade do traçado e a
comparação auditiva com escuta efetiva. A consolidação acadêmica e
a entrega ao professor permanecem nas etapas posteriores.
