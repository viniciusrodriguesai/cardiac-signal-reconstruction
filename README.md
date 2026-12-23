# Cardiac Signal Reconstruction from Images

Digital Image Processing project, UFPB 2026.2, taught by Professor Leonardo. The program approximately reconstructs the Normal, Still, and VSD traces from `Figure1.png` and generates a 16-bit mono PCM WAV at 5,000 Hz for each panel.

## Technologies and methods

Python 3.11, NumPy, OpenCV, Pillow, Matplotlib, and pytest, using classical digital image processing: segmentation, spatial correlation, Gaussian and median filtering, font-template OCR, time calibration, curve tracking, and PCM audio export.

## Installation on Windows

Use Python 3.11. Run in PowerShell:

```powershell
git clone https://github.com/viniciusrodriguesai/cardiac-signal-reconstruction.git
cd cardiac-signal-reconstruction
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Direct dependency versions are pinned in `requirements.txt`. NumPy supports masks, coordinates, and series. OpenCV computes connected components, color conversion, and glyph transforms. Pillow reads images and rasterizes fonts. Matplotlib generates the figures. Pytest runs the test suite. The standard `wave` library manages PCM.

### Local materials

| Path | Use |
|---|---|
| `data/raw/Figure1.png` | Required input to reconstruct the three signals. Use the original PNG provided by the professor. |
| `data/test_images/Shapes.png` and `data/test_images/testpat.1k.color2.tif` | Attachments for the experimental correlation trial, extracted locally from `Imagens.rar`. |
| `docs/references/Especificacao_do_Trabalho_Pratico.pdf`, `Imagens.rar`, `PDI2026.2.pdf`, and `content_2011_2_10_60824.pdf` | Assignment specification, attachments, lectures, and paper for reference. |

Links to the materials are in the [requirements matrix](docs/requirements.md), and the seven hashes are in the [stage 1 report](docs/development_reports/01_project_setup.md). The originals and outputs are local and ignored by Git.

## Generating the three WAVs

From the project root:

```powershell
.\.venv\Scripts\python.exe main.py
```

The command reads `data/raw/Figure1.png` and writes `outputs/audio/normal.wav`, `still.wav`, and `vsd.wav`. Each file has 2,500 frames, a duration of 0.500 s, and 5,044 bytes. The program reports progress and exits with an error code if the reconstruction cannot be verified.

```powershell
.\.venv\Scripts\python.exe main.py --input data/raw/Figure1.png --output outputs/ensaio
.\.venv\Scripts\python.exe main.py --font 'C:\path\LiberationSans-Regular.ttf'
```

OCR uses character templates from the available font. The default search tries Arial, Liberation Sans, and Pillow's embedded font. On Windows, Arial and Liberation Sans 2.1.5 recognized all 33 labels. In a trial with the embedded font, Normal failed and Still had one unconfirmed label. If OCR fails, provide the full path to one of the fonts that worked. Fonts are local. [Liberation Sans license](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE)

## How the processing works

| Module | Responsibility |
|---|---|
| `main.py` and `src/pipeline.py` | Command-line interface, integration, logging, and publication of the outputs. |
| `segmentation.py` and `preprocessing.py` | Detect the three panels and separate curve, grid, axes, and annotations. |
| `correlation.py` and `filtering.py` | float64 spatial correlation with four loops and zero padding. Gaussian and median filters. |
| `decimal_recognition.py` and `time_calibration.py` | Recognize decimals using font templates and associate them with the times. |
| `signal_extraction.py` | Tracks the curve bands, inverts y into relative amplitude, and interpolates at 5,000 Hz. |
| `audio_export.py` | Computes the shared gain, quantizes, writes PCM, and verifies headers and samples. |
| `validation_figures.py`, `audio_analysis.py`, and `audio_preview.py` | Generate figures, compare the re-read WAVs, and assemble a listening preview. |

The pipeline computes each output from the image and writes first to a temporary area. It publishes only the complete set after internal checks. Errors produce a nonzero code and remove temporary files. A single-panel execution is not supported.

## Evidence, comparison, and listening

The run saves `outputs/intermediate/integrated_validation/`. The folder includes `original.png`, `detected_panels.png`, one `*_curve.png` per panel, `figure1_reconstructed.png`, `validation_summary.json`, and `validation_summary.md`. These files show the detection, the extracted curves, and the overlay.

```powershell
.\.venv\Scripts\python.exe -m src.audio_analysis
.\.venv\Scripts\python.exe -m src.audio_preview
Invoke-Item .\outputs\audio_preview\comparison_preview.wav
```

The analysis adds `audio_metrics.json`, `audio_metrics.csv`, and `energy_comparison.png`. The preview plays Normal, Still, and VSD with 0.25 s of silence between them. Listening confirmed that the three sounds are audible. The quantitative and perceptual details are in the [audio analysis](docs/development_reports/08_audio_analysis.md) and the [listening report](docs/development_reports/09_audio_listening.md).

## Tests and results

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests main.py
```

The suite contains 242 cases. In the main environment, all of them passed. In the clean clone with the attachments, 241 passed and one skipped because `outputs/` was absent. See the [final report](docs/development_reports/11_final_validation.md).

Two clean runs produced the same three WAVs, byte for byte. The series and the 7,500 PCM codes were reproduced. The maximum absolute differences between the reproduced and reference series were 0.0, and the codes matched exactly.

The main limitations are the absence of the original signal and a reference curve, local materials, 8-bit input resolution, and reliance on a supported font for OCR. The reconstruction is approximate and does not establish clinical or acoustic fidelity.
