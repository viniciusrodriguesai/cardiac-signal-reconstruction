# Reconstrução de sinais cardíacos a partir de imagens

Trabalho prático de **Introdução ao Processamento Digital de Imagens — UFPB
2026.2**, professor Leonardo. Entrega prevista: **30/11/2026**, conforme a
especificação oficial. Confirmar com o professor a data e o horário da apresentação.

**Etapas 1–8 concluídas.** A régua de cada painel foi lida automaticamente.
Normal, Still e VSD têm 2.500 amostras a 5.000 Hz em cada WAV PCM de 16 bits
mono, com duração de 0,500 s. R01–R12 estão atendidos no escopo verificado.

O projeto extrai automaticamente os traçados Normal, Still e VSD da
Figure1.png para a reconstrução aproximada de três sinais de áudio. Uma imagem de
forma de onda tem resolução limitada; ela não permite prometer recuperação
perfeita da gravação original nem sustenta diagnóstico médico.

## Funcionamento esperado

1. Usar a correlação 2D própria, implementada no domínio espacial, com zero
   padding, máscaras pares ou ímpares e tamanho de saída preservado.
2. Separar automaticamente os três gráficos e remover grade, eixos, escalas,
   textos e anotações, preservando as curvas.
3. Aplicar Gaussiano e Sobel com a função própria e avaliar os efeitos
   sobre os traçados.
4. Converter pixels em amplitude/tempo, interpolar lacunas justificadas e reamostrar.
5. Exportar normal.wav, still.wav e vsd.wav, mono PCM de 16 bits a 5.000 Hz.

É proibido substituir a correlação exigida por cv2.filter2D,
scipy.signal.correlate2d ou equivalente. Não usar deep learning, IA para extrair
curvas ou recortes manuais como solução final. Ler [AGENTS.md](AGENTS.md) antes
de desenvolver. Os requisitos oficiais e as restrições adicionais têm
proveniência separada em [docs/requirements.md](docs/requirements.md).

## Tecnologias e compatibilidade

Referência: Python 3.11. A correlação foi verificada no Windows com Python 3.11.0.
As dependências diretas estão fixadas em [requirements.txt](requirements.txt).

| Biblioteca | Versão | Finalidade e limite acadêmico |
|---|---|---|
| NumPy | 2.2.6 | arrays, tipos e cálculos auxiliares; não substitui os laços de correlação |
| OpenCV | 4.12.0.88 | rotulagem de componentes conexos na segmentação; para a filtragem exigida, usar o operador de correlação do grupo |
| Matplotlib | 3.10.7 | figuras de comparação e estudo; não extrai as curvas |
| Pillow | 12.0.0 | abrir/verificar formatos e metadados; não faz a correlação do grupo |
| Pytest | 8.4.2 | testes unitários, com oráculos independentes |
| wave | biblioteca padrão | escrita e releitura de WAV PCM |

O OpenCV selecionado requer NumPy >=2,<2.3 em Python >=3.9; NumPy 2.2.6
atende a isso. Todas as versões diretas selecionadas declaram suporte ao Python
3.11 nos metadados do PyPI. A escolha é uma base fixa e compatível, sem exigir
a versão mais recente. Consultas: [NumPy](https://pypi.org/project/numpy/2.2.6/),
[OpenCV](https://pypi.org/project/opencv-python/4.12.0.88/),
[Matplotlib](https://pypi.org/project/matplotlib/3.10.7/),
[Pillow](https://pypi.org/project/pillow/12.0.0/) e
[Pytest](https://pypi.org/project/pytest/8.4.2/).
Dependências transitivas não estão travadas; o relatório registra as versões
efetivamente instaladas. Reproduzir versões diretas não garante identidade
bit a bit entre diferentes sistemas operacionais.

## Estrutura

```text
cardiac-signal-reconstruction/
├── data/
│   ├── raw/                  # Figure1.png local e .gitkeep
│   └── test_images/          # Shapes.png e testpat.1k.color2.tif locais
├── docs/
│   ├── references/           # originais e derivados locais, ignorados
│   ├── development_reports/
│   │   ├── 01_project_setup.md
│   │   ├── 02_correlation.md
│   │   ├── 03_correlation_tests.md
│   │   ├── 04_segmentation.md
│   │   ├── 05_graphical_elements_removal.md
│   │   ├── 06_spatial_filtering.md
│   │   ├── 07_signal_extraction.md
│   │   └── 08_audio_reconstruction.md
│   ├── requirements.md
│   ├── implementation_plan.md
│   └── validation_plan.md
├── src/
│   ├── __init__.py
│   ├── correlation.py
│   ├── segmentation.py
│   ├── preprocessing.py
│   ├── filtering.py
│   ├── signal_extraction.py
│   ├── decimal_recognition.py
│   ├── time_calibration.py
│   └── audio_export.py
├── tests/
│   ├── __init__.py
│   ├── test_correlation.py
│   ├── correlation_experiments.py
│   ├── test_segmentation.py
│   ├── segmentation_experiments.py
│   ├── test_preprocessing.py
│   ├── preprocessing_experiments.py
│   ├── test_filtering.py
│   ├── filtering_experiments.py
│   ├── test_signal_extraction.py
│   ├── signal_extraction_experiments.py
│   ├── test_time_calibration.py
│   ├── time_calibration_experiments.py
│   └── test_audio_export.py
├── outputs/
│   ├── intermediate/
│   ├── waveforms/
│   └── audio/
├── main.py
├── pytest.ini
├── requirements.txt
├── .gitignore
├── AGENTS.md
├── LICENSE
└── README.md
```

Os módulos em `src/` cobrem da correlação à exportação WAV. Os diretórios de
dados, referências e resultados têm .gitkeep versionado. A licença
MIT preexistente aplica-se ao código do projeto, sem conceder direitos sobre
artigos ou materiais de terceiros, que não são incluídos no Git.

## Instalação e configuração

No Windows/PowerShell, a partir da raiz:

```powershell
python --version
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

Nesta sessão, `python` já apontava para 3.11.0 e foi usado `python -m venv .venv`.
A ativação é opcional: se o PowerShell bloquear o script de ativação, usar
diretamente `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
Não é necessário mudar a política de execução global.

No Linux, com Python 3.11 instalado:

```bash
python3.11 --version
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Os comandos Linux são instruções; não foram executados nesta sessão Windows.
Não há variáveis secretas, serviços pagos ou credenciais exigidas pelo pipeline.

## Materiais oficiais: obtenção local

Confirme o .gitignore antes de copiar qualquer arquivo. Baixe as versões originais
pelos links autorizados e mantenha nomes e bytes intactos:

| Material | Fonte | Destino local |
|---|---|---|
| Especificação | [Drive](https://drive.google.com/file/d/1JsPPJdiPAcjzo6NnVNN6LbLqCtfxAi-2/view) | docs/references/Especificacao_do_Trabalho_Pratico.pdf |
| Figure1.png | [Drive](https://drive.google.com/file/d/19Njv37QERAqe_0tCCcmtF5CRKtFbHt2i/view) | data/raw/Figure1.png |
| Imagens.rar | [Drive](https://drive.google.com/file/d/1wpg772GTR1Fi7yTv6XlaQtItMfAbkpus/view) | docs/references/Imagens.rar |
| Artigo | [Drive](https://drive.google.com/file/d/1k4asY3dHNmMccDb6B3ncohwbzxR5YTz_/view) | docs/references/content_2011_2_30_60024.pdf |
| Slides | [Drive](https://drive.google.com/file/d/1PidiE0T_w8pcDObM0srGZbg6xOGspKg_/view) | docs/references/PDI2026.2.pdf |

Extrair Imagens.rar em data/test_images/. No Windows desta sessão funcionou:

```powershell
tar -tf docs/references/Imagens.rar
tar -xf docs/references/Imagens.rar -C data/test_images
git check-ignore -v data/raw/Figure1.png data/test_images/Shapes.png docs/references/Imagens.rar
Get-FileHash -Algorithm SHA256 data/raw/Figure1.png
```

Em outros sistemas, verificar se o tar instalado suporta RAR ou usar um extrator
compatível, inspecionando caminhos antes de extrair. Conteúdo esperado:
Shapes.png e testpat.1k.color2.tif. Hashes/tamanhos estão no relatório.
Se o acesso falhar em outra máquina, solicitar acesso ao responsável e colocar
o arquivo no destino indicado; não criar substitutos fictícios.

[Pasta do trabalho](https://drive.google.com/drive/folders/1WcjtFEn9VnPwrXGN6cb_j4kOSHgGEJr_)
e [registro no Notion](https://app.notion.com/p/3e6c15ab763481aeaffee12fe799b0ef).
Não publicar originais, artigos ou intermediários sem autorização.

## Execução e verificações disponíveis

A partir da raiz do repositório, com o ambiente ativado, execute um exemplo
da função implementada:

```powershell
python -c "from src.correlation import correlate2d; print(correlate2d([[1, 2], [3, 4]], [[1, 2], [3, 4]]))"
```

O resultado é `[[4.0, 11.0], [14.0, 30.0]]`. A função aceita matrizes 2D
de imagem e máscara, usa âncora `(m // 2, n // 2)` e retorna `float64`.
O contrato, os cálculos manuais e as verificações executadas estão no
[relatório da Etapa 2](docs/development_reports/02_correlation.md).

Para verificar a preparação do ambiente:

```text
python main.py
python -m compileall -q src tests main.py
python -c "import numpy, cv2, matplotlib, PIL, pytest, wave"
python -c "import src.correlation, src.segmentation, src.preprocessing, src.filtering, src.signal_extraction, src.audio_export"
python -m pytest -q
```

`python main.py` encerra sem saída e sem criar arquivos. Os módulos de
processamento são usados por importação. Compilação e imports verificam o
ambiente. A suíte com 149 casos roda com `python -m pytest -v` ou
`python -m pytest -q`, com os anexos oficiais instalados.
O `pytest.ini` limita a descoberta a `tests/`. O comando abaixo usa a
`.venv` do Windows para reproduzir os 14 ensaios em resolução integral.

```powershell
.venv/Scripts/python.exe -m tests.correlation_experiments
```

Coloque os dois anexos oficiais em `data/test_images/` conforme as instruções
de materiais acima. O executor verifica o SHA-256, converte as imagens para
cinza e gera painéis PNG, respostas float64 em NPY e `medicoes.json` no
diretório local ignorado `outputs/intermediate/correlation_tests/`.
Veja o [relatório da Etapa 3](docs/development_reports/03_correlation_tests.md)
e o [plano de validação](docs/validation_plan.md).

### Reproduzir a segmentação

Com a Figure1.png oficial em `data/raw/`, execute:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_segmentation.py
.\.venv\Scripts\python.exe -m tests.segmentation_experiments
```

`segment_graphs(image)` recebe uma matriz RGB `uint8` e retorna, de cima
para baixo, Normal, Still e VSD. Cada objeto contém a caixa na imagem
original, a posição, as dimensões e um recorte RGB. As caixas seguem
`(x0, y0, x1, y1)` com limites finais exclusivos. O executor grava as
evidências em `outputs/intermediate/segmentation/`, pasta local ignorada.
Os testes que dependem do anexo são ignorados se ele estiver ausente.
Veja o [relatório da Etapa 4](docs/development_reports/04_segmentation.md).

### Reproduzir a limpeza dos gráficos

Com o anexo oficial em `data/raw/`, a partir da raiz:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_preprocessing.py
.\.venv\Scripts\python.exe -m tests.preprocessing_experiments
```

`preprocess_graph(roi)` recebe cada `GraphROI` de `segment_graphs`.
O resultado contém o traçado RGB limpo, a cópia da ROI original, as máscaras
booleanas, as caixas locais e globais, e a régua RGB. Projeções localizam a
plotagem e a grade. Componentes conexos distinguem os rótulos azuis do traçado.

O executor confere o SHA-256, grava os PNGs e o JSON na pasta local ignorada
`outputs/intermediate/preprocessing/` e gera `comparison.png`. Nas sobreposições,
verde indica preservado, vermelho indica removido e laranja sinaliza incerteza.
A série temporal será tratada na Etapa 7. O teste sintético de contato preserva
texto e curva se formam um componente ambíguo.
Veja o [relatório da Etapa 5](docs/development_reports/05_graphical_elements_removal.md).

### Reproduzir a filtragem espacial

```powershell
.\.venv\Scripts\python.exe -m tests.filtering_experiments
.\.venv\Scripts\python.exe -m pytest -q tests/test_filtering.py
```

O executor verifica o SHA-256 da Figure1.png, segmenta e limpa os três
painéis e aplica filtros à máscara de cada ROI. A Gaussiana usa máscaras
3 × 3 e 5 × 5, com sigma de 0,55 a 1,10 px. Sobel é aplicado diretamente
à máscara original e a cada imagem suavizada. Os dois filtros chamam
`src.correlation.correlate2d` e retornam imagens de mesma forma em `float64`.

Os resultados ficam em `outputs/intermediate/filtering/`, com subpastas
`normal/`, `still/` e `vsd/`. A máscara booleana, o RGB limpo e a régua
permanecem disponíveis. Os arquivos `response.npz` guardam os dados brutos
e os PNGs mostram as respostas em escalas fixas. O JSON da pasta registra
as caixas, os pesos, os tempos, os intervalos de resposta e as comparações
diagnósticas. O experimento faz quatro chamadas por operação e por painel,
incluindo aquecimento, e pode levar alguns minutos.
Consulte os parâmetros, as medidas e as recomendações para a próxima etapa
no [relatório da Etapa 6](docs/development_reports/06_spatial_filtering.md).

## Extração temporal e reamostragem

O executor reutiliza as réguas RGB, as máscaras de grade e as trajetórias
espaciais salvas pelas Etapas 5 e 7. Rode na raiz com os intermediários locais
já presentes. Em um clone com a figura local e sem os intermediários, execute
primeiro `python -m tests.preprocessing_experiments` e depois
`python -m tests.signal_extraction_experiments` no ambiente do projeto.

```powershell
.\.venv\Scripts\python.exe -m tests.time_calibration_experiments
.\.venv\Scripts\python.exe -m pytest -q
```

O reconhecedor clássico gera os modelos de algarismos, ponto e vírgula com
Pillow. A execução validada usou Arial, localizada automaticamente no Windows.
O executor aceita `--font caminho.ttf` para outra fonte com dígitos tabulares.
As marcas da grade confirmam as hipóteses de leitura. O ajuste rejeita escalas
inconsistentes e usa as duas extremidades reconhecidas para medir a duração.

Os arquivos locais `outputs/waveforms/{normal,still,vsd}/extracted_time_series.npz`
conservam o traçado e as incertezas do raster. Os arquivos `resampled_5000hz.npz`
guardam tempos, amplitudes em pixels e a máscara `boundary_held` da extensão
constante nas bordas. As ampliações, os caracteres segmentados, os modelos,
os resíduos e o comparativo estão em `outputs/intermediate/time_calibration/`.
O [relatório da Etapa 7](docs/development_reports/07_signal_extraction.md)
registra os valores lidos, as ambiguidades e os limites de resolução.

## Gerar e reproduzir os WAVs

Na raiz do projeto, com os três `resampled_5000hz.npz` e os metadados da
calibração disponíveis conforme a seção anterior, execute:

```powershell
.\.venv\Scripts\python.exe main.py
```

O comando reutiliza os NPZ da Etapa 7, aplica um ganho compartilhado e relê
cada WAV para conferir o formato e todas as amostras. Os três arquivos ficam em
`outputs/audio/`. Os dados brutos, o comparativo visual e os metadados ficam
em `outputs/intermediate/audio_export/`. As saídas são locais e ignoradas pelo Git.

Para ouvir em sequência no Windows, na raiz do projeto:

```powershell
foreach ($nome in 'normal', 'still', 'vsd') {
    $wav = (Resolve-Path "outputs/audio/$nome.wav").Path
    (New-Object System.Media.SoundPlayer -ArgumentList $wav).PlaySync()
}
```

O ganho preserva as diferenças de amplitude em pixels e mantém zero como
referência. Os painéis têm escalas percentuais normalizadas e o raster
limita a resolução da reconstrução. As métricas e fórmulas constam no
[relatório da Etapa 8](docs/development_reports/08_audio_reconstruction.md).

## Estado, limites e próximos passos

A validação integrada e a comparação auditiva detalhada pertencem à Etapa 9.
O relatório acadêmico final pertence à Etapa 10.
O artigo usou aquisição a 8.000 Hz e seleção manual; o trabalho exige 5.000 Hz
e processamento automático. Não reproduzir os métodos do artigo fora do escopo.
A Etapa 6 preserva a máscara limpa como entrada principal. O Gaussiano
de 3 × 3 com sigma de 0,55 px e as respostas assinadas de Sobel são
auxiliares. No VSD denso, a prioridade é a máscara e o Sobel direto
porque máscaras de 5 × 5 unem trechos próximos. A malha de 5.000 Hz representa
a interpolação do traçado preservado. O raster disponibiliza cerca de uma
posição horizontal a cada 0,75 ms.
Consultar o
[plano completo](docs/implementation_plan.md) e o
[relatório da Etapa 1](docs/development_reports/01_project_setup.md).
Haverá relatório independente por etapa, culminando em relatório acadêmico PDF
para envio e impressão, com métodos, resultados reais, comparações e limitações.

## Referências verificadas

- LEONARDO. Introdução ao Processamento Digital de Imagens, 2026.2.
  Especificação do Trabalho Prático, 2 p., entrega 30/11/2026. Arquivo oficial acima.
- TOMAS, Božo; ZELENIKA, Darko; RONČEVIĆ, Željko; KRTALIĆ, Antonija.
  Classification of Pathologic and Innocent Heart Murmur Based on Multimedia
  Presentations of Acoustic Heart Signals. CONTENT 2011, p. 34–37.
  IARIA, 2011. ISBN 978-1-61208-157-1. Dados conferidos no PDF fornecido.
- Slides da disciplina: PDI2026.2.pdf, 465 páginas. Rodapé observado:
  PDI/Leonardo V Batista. A autoria técnica embutida no PDF não foi usada
  para atribuir coautoria; ver passagens relevantes em docs/requirements.md.
