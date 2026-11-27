"""Gera evidências locais com python -m tests.filtering_experiments."""

import json
import platform
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
from statistics import median
from time import perf_counter

import cv2
import numpy as np
from PIL import Image, ImageDraw, __version__ as pillow_version

from src.filtering import SOBEL_X, SOBEL_Y, gaussian_filter, gaussian_kernel, sobel_filter
from src.preprocessing import preprocess_graph
from src.segmentation import segment_graphs
from tests.preprocessing_experiments import FIGURE_SHA256
from tests.segmentation_experiments import ROOT, SOURCE


DESTINATION = ROOT / "outputs" / "intermediate" / "filtering"
GAUSSIANS = {"gauss_3x3_055": (3, 0.55), "gauss_3x3_080": (3, 0.8),
             "gauss_5x5_080": (5, 0.8), "gauss_5x5_110": (5, 1.1)}
THRESHOLDS = (0.25, 0.50, 0.75)
REPETITIONS = 3
# Recortes de inspeção em (x0, y0, x1, y1) local. O filtro sempre usa a ROI inteira.
WINDOWS = {
    "normal": {"base": (35, 101, 135, 127), "S1": (160, 20, 238, 177),
               "S2": (510, 0, 568, 204)},
    "still": {"base": (32, 93, 130, 120), "S1": (167, 56, 213, 143),
              "SM": (272, 80, 341, 136), "S2": (517, 54, 594, 171)},
    "vsd": {"base": (23, 91, 84, 120), "denso": (213, 40, 435, 175),
            "extremos": (326, 8, 374, 204)},
}


def _measure(operation, *args):
    """Aquece uma vez e cronometra chamadas em memória, sem I/O."""
    result = operation(*args)
    elapsed = []
    for _ in range(REPETITIONS):
        start = perf_counter()
        result = operation(*args)
        elapsed.append((perf_counter() - start) * 1000)
    return result, {"samples": elapsed, "min": min(elapsed),
                    "median": median(elapsed), "max": max(elapsed)}


def _range(values):
    """Registra os extremos finitos e a quantidade de valores indefinidos."""
    finite = values[np.isfinite(values)]
    return {
        "min": float(finite.min()) if finite.size else None,
        "max": float(finite.max()) if finite.size else None,
        "undefined": values.size - finite.size,
    }


def _geometry(mask, box):
    """Descreve a ocupação 2D da caixa sem estimar uma linha central."""
    x0, y0, _, _ = box
    ys, xs = np.nonzero(mask)
    counts = mask.sum(axis=0)
    occupied = np.flatnonzero(counts)
    return {
        "pixels": len(xs),
        "bbox_inclusive_xyxy": [x0 + int(xs.min()), y0 + int(ys.min()),
                                x0 + int(xs.max()), y0 + int(ys.max())] if xs.size else None,
        "occupied_columns": len(occupied),
        "max_internal_empty_columns": int((np.diff(occupied) - 1).max(initial=0)),
        "occupied_column_pixels_median": float(np.median(counts[occupied])) if xs.size else None,
        "components_8": cv2.connectedComponents(mask.astype(np.uint8), connectivity=8)[0] - 1,
    }


def _filled_gaps(original, selected):
    """Conta lacunas de 1 a 3 px totalmente preenchidas entre extremos mantidos."""
    eligible = filled = 0
    for before, after in zip(original, selected, strict=True):
        sites = np.flatnonzero(before)
        for index in np.flatnonzero((np.diff(sites) >= 2) & (np.diff(sites) <= 4)):
            first, last = sites[index:index + 2]
            eligible += 1
            filled += int(after[first:last + 1].all())
    return {"eligible": eligible, "filled": filled}


def _region(trace, smooth, box):
    """Compara níveis fixos à entrada e registra a intensidade nos pixels originais."""
    x0, y0, x1, y1 = box
    original = trace[y0:y1, x0:x1]
    filtered = smooth[y0:y1, x0:x1]
    levels = {}
    for threshold in THRESHOLDS:
        mask = filtered >= threshold
        levels[f"{threshold:.2f}"] = _geometry(mask, box) | {
            "original_pixels_below_level": int((original & ~mask).sum()),
            "background_pixels_at_or_above_level": int((~original & mask).sum()),
            "horizontal_gaps": _filled_gaps(original, mask),
            "vertical_gaps": _filled_gaps(original.T, mask.T),
        }
    return {"levels": levels, "original_pixel_intensity": _range(filtered[original]),
            "median_original_pixel_intensity": float(np.median(filtered[original])) if original.any() else None}


def _border(shape, radius):
    band = np.ones(shape, dtype=bool)
    band[radius:-radius, radius:-radius] = False
    return band


def _gradient_metadata(result, radius):
    band = _border(result.magnitude.shape, radius)
    return {
        "arrays": {name: _range(values) for name, values in vars(result).items()},
        "roi_margin_radius": radius,
        "roi_margin_magnitude": _range(result.magnitude[band]),
        "roi_margin_nonzero": int(np.count_nonzero(result.magnitude[band])),
    }


def _preview(values, low, high):
    """Converte níveis para PNG com escala fixa para todas as ROIs e variantes."""
    grayscale = np.rint(np.clip((values - low) / (high - low), 0, 1) * 255)
    return Image.fromarray(grayscale.astype(np.uint8))


def _save_gradient(path, result):
    images = [_preview(result.gx, -4, 4), _preview(result.gy, -4, 4),
              _preview(result.magnitude, 0, np.sqrt(32))]
    for name, image in zip(("gx", "gy", "magnitude"), images, strict=True):
        image.save(path / f"{name}.png")


def _sheet(path, columns, rows, zoom=1):
    """Monta comparativos com posições idênticas e ampliação por vizinho próximo."""
    margin, caption = 12, 24
    width = max(image.width for row in rows for _, image in row) * zoom
    row_heights = [max(image.height for _, image in row) * zoom + caption + margin
                   for row in rows]
    canvas = Image.new("RGB", (margin + columns * (width + margin), margin + sum(row_heights)), "white")
    draw = ImageDraw.Draw(canvas)
    y = margin
    for row, row_height in zip(rows, row_heights, strict=True):
        for index, (title, image) in enumerate(row):
            x = margin + index * (width + margin)
            draw.text((x, y), title, fill="#202020")
            view = image.resize((image.width * zoom, image.height * zoom), Image.Resampling.NEAREST)
            canvas.paste(view, (x, y + caption))
        y += row_height
    canvas.save(path)


def _save_comparisons(path, windows):
    """Compõe os comparativos a partir das respostas locais já gravadas."""
    labels = (("Gx | bordas verticais", "gx"), ("Gy | bordas horizontais", "gy"),
              ("Magnitude", "magnitude"))
    sources = [("Máscara limpa | Sobel direto", path / "trace_mask.png", path / "sobel_direct")]
    with Image.open(path / "trace_mask.png") as preview:
        selections = {"Original": preview.copy()}
    for name, (size, sigma) in GAUSSIANS.items():
        variant = path / name
        title = f"{size} x {size}, sigma {sigma:.2f}"
        sources.append((title, variant / "gaussian.png", variant))
        with np.load(variant / "response.npz", allow_pickle=False) as response:
            selections[title] = _preview(response["gaussian"] >= 0.5, 0, 1)

    rows = []
    for title, path_to_input, folder in sources:
        with Image.open(path_to_input) as preview:
            row = [(title, preview.copy())]
        for label, name in labels:
            with Image.open(folder / f"{name}.png") as preview:
                row.append((label, preview.copy()))
        rows.append(row)
    _sheet(path / "comparison.png", 4, rows)
    _sheet(path / "details_at_050.png", len(selections),
           [[(f"{label} | {title}", image.crop(box)) for title, image in selections.items()]
            for label, box in windows.items()], zoom=2)


def _save_graph(graph):
    signal = graph.original.signal
    path = DESTINATION / signal
    path.mkdir(parents=True, exist_ok=True)
    trace = graph.trace_mask
    height, width = trace.shape
    roi_box = (0, 0, width, height)
    windows = WINDOWS[signal]
    regions = {"roi": roi_box, **windows}
    _preview(trace, 0, 1).save(path / "trace_mask.png")
    np.save(path / "trace_mask.npy", trace, allow_pickle=False)
    Image.fromarray(graph.clean).save(path / "clean_rgb.png")
    Image.fromarray(graph.ruler_image).save(path / "time_ruler.png")
    _preview(graph.ambiguous_mask, 0, 1).save(path / "ambiguous_mask.png")

    direct, direct_ms = _measure(sobel_filter, trace)
    direct_path = path / "sobel_direct"
    direct_path.mkdir(exist_ok=True)
    np.savez_compressed(direct_path / "response.npz", **vars(direct))
    _save_gradient(direct_path, direct)
    variants = {}
    for name, (size, sigma) in GAUSSIANS.items():
        smooth, gaussian_ms = _measure(gaussian_filter, trace, size, sigma)
        gradient, sobel_ms = _measure(sobel_filter, smooth)
        variant = path / name
        variant.mkdir(exist_ok=True)
        np.savez_compressed(variant / "response.npz", gaussian=smooth, **vars(gradient))
        _preview(smooth, 0, 1).save(variant / "gaussian.png")
        _save_gradient(variant, gradient)
        band = _border(trace.shape, size // 2)
        variants[name] = {
            "gaussian_elapsed_ms": gaussian_ms, "sobel_elapsed_ms": sobel_ms,
            "gaussian_range": _range(smooth), "roi_margin_gaussian": _range(smooth[band]),
            "foreground_sum_over_roi": float(smooth.sum()),
            "sobel": _gradient_metadata(gradient, size // 2 + 1),
            "diagnostics": {label: _region(trace, smooth, box) for label, box in regions.items()},
        }

    _save_comparisons(path, windows)
    rx, ry = graph.original.bbox[:2]
    x0, y0, x1, y1 = graph.ruler_bbox
    return {
        "signal": signal, "position": graph.original.position, "shape_yx": trace.shape,
        "roi_global_bbox": graph.original.bbox, "plot_local_bbox": graph.plot_bbox,
        "plot_global_bbox": graph.plot_global_bbox, "ruler_local_bbox": graph.ruler_bbox,
        "ruler_global_bbox": (rx + x0, ry + y0, rx + x1, ry + y1),
        "preprocessing_parameters": asdict(graph.parameters),
        "preprocessing_warnings": graph.warnings,
        "ambiguous_pixels": int(graph.ambiguous_mask.sum()),
        "diagnostic_boxes": regions,
        "input_roi_border_1px_trace_pixels": int(trace[_border(trace.shape, 1)].sum()),
        "input": {label: _geometry(trace[b:d, a:c], (a, b, c, d))
                  for label, (a, b, c, d) in regions.items()},
        "sobel_direct": _gradient_metadata(direct, 1) | {"elapsed_ms": direct_ms},
        "variants": variants,
    }


def main():
    """Reprocessa a Figure1 oficial e exporta arrays, PNGs e medidas locais."""
    content = SOURCE.read_bytes()
    digest = sha256(content).hexdigest()
    if digest != FIGURE_SHA256:
        raise ValueError("O SHA-256 de Figure1.png difere do anexo oficial.")
    with Image.open(BytesIO(content)) as image:
        rgb = np.array(image)
    results = []
    for roi in segment_graphs(rgb):
        results.append(_save_graph(preprocess_graph(roi)))
        print(f"{roi.signal}: resultados gravados", flush=True)
    metadata = {
        "source_sha256": digest, "source_shape_yxc": rgb.shape,
        "environment": {"python": platform.python_version(), "system": platform.platform(),
                        "numpy": np.__version__, "pillow": pillow_version, "opencv": cv2.__version__},
        "coordinates": "base zero, y para baixo, caixas com fim exclusivo exceto bbox_inclusive_xyxy",
        "input_and_outputs": "ROI integral, máscara 0/1, respostas float64, zero padding",
        "thresholds_for_diagnosis": THRESHOLDS,
        "diagnostic_notes": [
            "Janelas de inspeção são posteriores à aplicação na ROI inteira.",
            "O suporte 2D e as lacunas descrevem diferenças no raster, sem oráculo de áudio.",
            "Orientação em radianos, indefinida (NaN) quando a magnitude é zero.",
        ],
        "preview_scales": {"gaussian": [0, 1], "gx_and_gy": [-4, 4],
                           "magnitude": [0, float(np.sqrt(32))]},
        "warmup_calls": 1, "measured_calls": REPETITIONS,
        "sobel_x": SOBEL_X, "sobel_y": SOBEL_Y,
        "gaussian_kernels": {name: {"size": size, "sigma": sigma,
                                    "weights": gaussian_kernel(size, sigma).tolist()}
                             for name, (size, sigma) in GAUSSIANS.items()},
        "results": results,
    }
    (DESTINATION / "filtering_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(DESTINATION)


if __name__ == "__main__":
    main()
