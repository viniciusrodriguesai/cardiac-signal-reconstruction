# Reconstrução de sinais cardíacos a partir de imagem

Trabalho de Processamento Digital de Imagens, UFPB 2026.2, professor Leonardo. O programa reconstrói aproximadamente os traçados Normal, Still e VSD da `Figure1.png` e gera um WAV mono PCM de 16 bits a 5.000 Hz para cada painel.

## Instalação no Windows

Use Python 3.11 e acesso ao repositório privado. Execute no PowerShell:

```powershell
git clone https://github.com/viniciusrodriguesai/cardiac-signal-reconstruction.git
cd cardiac-signal-reconstruction
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

As versões diretas foram fixadas em `requirements.txt`. NumPy suporta máscaras, coordenadas e séries. OpenCV calcula componentes conexos, conversão de cor e transformação de glifos. Pillow lê imagens e rasteriza fontes. Matplotlib gera as figuras. Pytest executa a suíte. A biblioteca padrão `wave` gerencia o PCM.

### Materiais locais

| Caminho | Uso |
|---|---|
| `data/raw/Figure1.png` | Entrada obrigatória para reconstruir os três sinais. Use o PNG original fornecido pelo professor. |
| `data/test_images/Shapes.png` e `data/test_images/testpat.1k.color2.tif` | Anexos do ensaio experimental da correlação, extraídos localmente de `Imagens.rar`. |
| `docs/references/Especificacao_do_Trabalho_Pratico.pdf`, `Imagens.rar`, `PDI2026.2.pdf` e `content_2011_2_30_60024.pdf` | Especificação, anexos, aulas e artigo para consulta. |

Os links para os materiais estão na [matriz de requisitos](docs/requirements.md), e os sete hashes estão no [relatório da Etapa 1](docs/development_reports/01_project_setup.md). Os originais e as saídas são locais e ignorados pelo Git.

## Gerar os três WAVs

Na raiz do projeto:

```powershell
.\.venv\Scripts\python.exe main.py
```

O comando lê `data/raw/Figure1.png` e grava `outputs/audio/normal.wav`, `still.wav` e `vsd.wav`. Cada arquivo tem 2.500 frames, duração de 0,500 s e 5.044 bytes. O programa apresenta o progresso e finaliza com código de erro se a reconstrução não puder ser verificada.

```powershell
.\.venv\Scripts\python.exe main.py --input data/raw/Figure1.png --output outputs/ensaio
.\.venv\Scripts\python.exe main.py --font 'C:\caminho\LiberationSans-Regular.ttf'
```

O OCR usa modelos de caracteres da fonte disponível. A busca padrão tenta Arial, Liberation Sans e a fonte embutida no Pillow. Em Windows, Arial e Liberation Sans 2.1.5 reconheceram os 33 rótulos. Em um ensaio com a fonte embutida, o Normal falhou e o Still teve um rótulo sem confirmação. Se houver falha de OCR, informe o caminho completo de uma das fontes que funcionaram. As fontes são locais. [Licença da Liberation Sans](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE)

## Como o processamento funciona

| Módulo | Responsabilidade |
|---|---|
| `main.py` e `src/pipeline.py` | Interface de linha de comando, integração, registros e publicação das saídas verificadas. |
| `segmentation.py` e `preprocessing.py` | Detectam os três painéis, separam curva, grade, eixos e anotações, preservam a régua RGB. |
| `correlation.py` e `filtering.py` | Correlação espacial float64 com quatro laços e zero padding. Gaussiano leve e Sobel verificam a estrutura da máscara limpa. |
| `decimal_recognition.py` e `time_calibration.py` | Reconhecem decimais por modelos de fonte e associam rótulos a uma grade regular. |
| `signal_extraction.py` | Rastreia as bandas da curva, inverte y para amplitude relativa e interpola na malha temporal. |
| `audio_export.py` | Calcula o ganho compartilhado, quantiza, grava PCM e verifica cabeçalhos e amostras. |
| `validation_figures.py`, `audio_analysis.py` e `audio_preview.py` | Geram figuras, comparam os WAVs relidos e criam prévias de escuta. |

O pipeline calcula cada saída a partir da imagem e grava primeiro em uma área temporária. Ele publica os três WAVs como conjunto após a validação. Os scripts de experimentos em `tests/` ficam disponíveis para auditorias.

## Evidências, comparação e escuta

A execução salva `outputs/intermediate/integrated_validation/`. A pasta inclui `original.png`, `detected_rois.png`, `processing_overview.png`, `masks_and_filters.png`, `time_calibration.png` e `metadata.json`. Cada subpasta de painel contém o recorte RGB, a régua, a imagem limpa, as máscaras, respostas dos filtros, trajetória, série reamostrada e códigos PCM. Em uma nova execução, a evidência integrada corresponde à execução mais recente. Use `--output` para manter ensaios em pastas diferentes.

```powershell
.\.venv\Scripts\python.exe -m src.audio_analysis
.\.venv\Scripts\python.exe -m src.audio_preview
Invoke-Item .\outputs\audio_preview\comparison_preview.wav
```

A análise acrescenta `audio_metrics.json`, `audio_metrics.csv` e `energy_comparison.png`. A prévia reproduz Normal, Still e VSD nessa ordem, com três cópias idênticas de cada trecho, 250 ms de silêncio entre repetições e 750 ms entre sinais. O volume do reprodutor deve ser o mesmo para os três trechos. Registre a posição aproximada dos eventos, a energia percebida entre eles e quão contínuo ou interrompido cada trecho parece.

## Testes e resultados

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests main.py
```

A suíte contém 242 casos. No ambiente principal, todos passaram. No clone limpo com os anexos, 241 passaram e o ensaio histórico de exportação foi ignorado por exigir os NPZ e metadados da Etapa 7. Os novos testes integrados geram suas próprias séries desde a imagem e usam diretórios temporários.

Duas execuções limpas produziram os mesmos três WAVs, byte a byte. As séries e os 7.500 códigos PCM coincidiram com a referência da Etapa 8, com zero saturação. Os requisitos técnicos R01–R12 foram verificados para a figura oficial. O estado individual de cada requisito está na [matriz](docs/requirements.md).

As amplitudes são relativas ao raster e expressas em pixels. A linha central de uma banda espessa pode atenuar picos quase verticais, especialmente no VSD. A interpolação de cerca de 670 colunas por janela de meio segundo produz uma malha de áudio uniforme, com resolução de origem limitada pelo raster. A gravação original é indisponível para comparação direta. A aplicação destina-se ao trabalho de PDI, sem finalidade diagnóstica. A escuta humana, o relatório final e a entrega acadêmica permanecem pendentes. [Relatório da Etapa 9](docs/development_reports/09_integrated_validation.md)
