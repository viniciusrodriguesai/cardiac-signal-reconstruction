"""Gera evidências locais da Etapa 4 com python -m tests.segmentation_experiments."""

import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import median
from time import perf_counter

import matplotlib
import numpy as np
from matplotlib.figure import Figure
from PIL import Image, ImageDraw

from src import segmentation


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "raw" / "Figure1.png"
DESTINATION = ROOT / "outputs" / "intermediate" / "segmentation"
REPETITIONS = 30


def _save_regions(image, regions):
    """Salva os recortes RGB e marca as caixas em uma cópia da figura."""
    annotated = Image.fromarray(image)
    drawing = ImageDraw.Draw(annotated)
    colors = ("#c23b22", "#00724e", "#962bb0")
    for roi, color in zip(regions, colors, strict=True):
        x0, y0, x1, y1 = roi.bbox
        drawing.rectangle((x0, y0, x1 - 1, y1 - 1), outline=color, width=2)
        drawing.text(
            (x0 + 40, y0 + 5), roi.signal.upper(), fill=color, stroke_width=1,
            stroke_fill="white",
        )
        Image.fromarray(roi.image).save(DESTINATION / f"{roi.signal}_roi.png")
    annotated.save(DESTINATION / "original_with_detected_rois.png")


def _save_mask(neutral, blue):
    """Salva as duas máscaras no mesmo PNG, em cinza e azul respectivamente."""
    mask = np.zeros((*neutral.shape, 3), dtype=np.uint8)
    mask[neutral] = (185, 185, 185)
    mask[blue] = (65, 155, 255)
    Image.fromarray(mask).save(DESTINATION / "segmentation_mask.png")


def _save_diagnostic_plots(image, neutral, blue):
    """Mostra a distribuição das máscaras por linha/coluna e dos níveis RGB."""
    matplotlib.use("Agg")
    for filename, axis, xlabel, title in (
        ("horizontal_projection.png", 1, "Linha y", "Contagem de pixels por linha"),
        ("vertical_projection.png", 0, "Coluna x", "Contagem de pixels por coluna"),
    ):
        figure = Figure(figsize=(10, 3.2), layout="constrained")
        axes = figure.subplots()
        axes.plot(neutral.sum(axis=axis), color="#4a4a4a", label="Neutros")
        axes.plot(blue.sum(axis=axis), color="#1954a6", label="Excesso de azul")
        axes.set(xlabel=xlabel, ylabel="Pixels", title=title)
        axes.legend()
        figure.savefig(DESTINATION / filename, dpi=140)

    figure = Figure(figsize=(10, 3.2), layout="constrained")
    axes = figure.subplots()
    for label, color, channel in zip(
        ("R", "G", "B"), ("#b82e2e", "#237341", "#1954a6"), image.transpose(2, 0, 1),
        strict=True,
    ):
        counts = np.bincount(channel.ravel(), minlength=256)
        levels = np.flatnonzero(counts)
        axes.plot(levels, counts[levels], color=color, label=label, alpha=0.8)
    axes.set(xlabel="Nível de intensidade", ylabel="Pixels (escala log)",
             title="Histograma por canal", yscale="log", xlim=(0, 255))
    axes.legend()
    figure.savefig(DESTINATION / "rgb_histogram.png", dpi=140)


def _metadata(image, image_hash, regions, blue, seconds):
    """Registra condições de detecção e tempo de processamento em memória."""
    height, width, channels = image.shape
    measurements = []
    for roi in regions:
        x0, y0, x1, y1 = roi.bbox
        measurements.append({
            "signal": roi.signal, "position": roi.position, "bbox": roi.bbox,
            "width": roi.width, "height": roi.height,
            "blue_column_fraction": float(blue[y0:y1, x0:x1].any(axis=0).mean()),
        })
    return {
        "image": {"width": width, "height": height, "channels": channels,
                  "mode": "RGB", "sha256": image_hash},
        "coordinates": "(x0, y0, x1, y1), base zero, limites finais exclusivos",
        "regions": measurements,
        "parameters": {
            "white_level": segmentation.WHITE_LEVEL,
            "neutral_tolerance": segmentation.NEUTRAL_TOLERANCE,
            "blue_excess": segmentation.BLUE_EXCESS,
            "connectivity": segmentation.CONNECTIVITY,
            "min_width_fraction": segmentation.MIN_WIDTH_FRACTION,
            "min_aspect_ratio": segmentation.MIN_ASPECT_RATIO,
            "max_aspect_ratio": segmentation.MAX_ASPECT_RATIO,
            "min_component_density": segmentation.MIN_COMPONENT_DENSITY,
            "min_blue_column_fraction": segmentation.MIN_BLUE_COLUMN_FRACTION,
        },
        "execution_ms": {
            "repetitions": len(seconds), "warmup_calls": 1,
            "min": 1000 * min(seconds), "median": 1000 * median(seconds),
            "max": 1000 * max(seconds),
        },
        "selection": [
            "Componentes neutros com largura, proporção e densidade suficientes.",
            "Fração mínima de colunas com excesso de azul dentro da caixa.",
            "Exatamente três candidatos verticalmente disjuntos em ordem a/b/c.",
        ],
        "limitations": [
            "Pressupõe fundo branco, estrutura quase neutra e traçados azuis.",
            "O azul pode incluir texto e bordas; serve como evidência de distribuição.",
            "O recorte guarda a régua temporal; a calibração pertence a outra etapa.",
        ],
    }


def main():
    """Mede a segmentação sobre uma imagem em memória e produz os arquivos locais."""
    original = SOURCE.read_bytes()
    with Image.open(BytesIO(original)) as figure:
        if figure.mode != "RGB":
            raise ValueError("A Figure1.png deve estar em RGB.")
        image = np.array(figure)

    regions = segmentation.segment_graphs(image)
    seconds = []
    for _ in range(REPETITIONS):
        start = perf_counter()
        segmentation.segment_graphs(image)
        seconds.append(perf_counter() - start)

    # As máscaras são calculadas novamente para diagnóstico, fora do benchmark.
    neutral, blue = segmentation._masks(image)
    DESTINATION.mkdir(parents=True, exist_ok=True)
    _save_regions(image, regions)
    _save_mask(neutral, blue)
    _save_diagnostic_plots(image, neutral, blue)
    result = _metadata(image, sha256(original).hexdigest(), regions, blue, seconds)
    encoded = json.dumps(result, indent=2, ensure_ascii=False)
    (DESTINATION / "segmentation_metadata.json").write_text(encoded + "\n", encoding="utf-8")
    print(f"Resultados em {DESTINATION}")
    print(f"Mediana de {result['execution_ms']['median']:.2f} ms")


if __name__ == "__main__":
    main()
