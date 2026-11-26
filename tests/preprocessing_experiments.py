"""Gera diagnósticos locais com python -m tests.preprocessing_experiments."""

import json
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
from statistics import median
from time import perf_counter

import cv2
import numpy as np
from PIL import Image, ImageDraw

from src.preprocessing import preprocess_graph
from src.segmentation import segment_graphs
from tests.segmentation_experiments import ROOT, SOURCE


DESTINATION = ROOT / "outputs" / "intermediate" / "preprocessing"
FIGURE_SHA256 = "46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b"
REPETITIONS = 30
PRESERVED_COLOR = (15, 135, 87)
REMOVED_COLOR = (207, 56, 70)
AMBIGUOUS_COLOR = (231, 135, 0)


def _save_result(result):
    """Exporta imagens RGB preservadas e máscaras binárias na resolução nativa."""
    path = DESTINATION / result.original.signal
    path.mkdir(parents=True, exist_ok=True)
    original = result.original.image
    x0, y0, x1, y1 = result.plot_bbox
    without_grid = original.copy()
    without_grid[result.grid_mask] = 255
    images = {
        "original_roi": original, "plot_area": original[y0:y1, x0:x1],
        "time_ruler": result.ruler_image, "without_grid": without_grid, "clean": result.clean,
    }
    bounds = Image.fromarray(original)
    ImageDraw.Draw(bounds).rectangle((x0, y0, x1 - 1, y1 - 1), outline="#15a878")
    bounds.save(path / "plot_bounds.png")

    masks = {
        "color_mask": result.color_mask, "grid_mask": result.grid_mask,
        "axis_mask": result.axis_mask, "annotation_mask": result.annotation_mask,
        "removed_blue_components": result.candidate_mask & ~result.trace_mask,
        "removed_mask": result.removed_mask, "candidate_mask": result.candidate_mask,
        "trace_mask": result.trace_mask, "ambiguous_mask": result.ambiguous_mask,
    }
    for name, mask in masks.items():
        Image.fromarray(mask.astype(np.uint8) * 255).save(path / f"{name}.png")

    # Fundo atenuado para situar os pixels marcados no RGB original.
    context = (original.astype(np.uint16) * 2 + 255 * 3) // 5
    removed = context.astype(np.uint8)
    removed[result.removed_mask] = REMOVED_COLOR
    images["removed_overlay"] = removed
    overlay = removed.copy()
    overlay[result.trace_mask] = PRESERVED_COLOR
    overlay[result.ambiguous_mask] = AMBIGUOUS_COLOR
    images["trace_overlay"] = overlay
    for name, image in images.items():
        Image.fromarray(image).save(path / f"{name}.png")


def _save_comparison(results):
    """Dispõe original e limpo em pares, sem redimensionar os dados dos painéis."""
    margin, gutter, title = 14, 16, 24
    width = max(result.original.width for result in results)
    height = margin + sum(title + result.original.height + gutter for result in results)
    canvas = Image.new("RGB", (2 * margin + 2 * width + gutter, height), "white")
    drawing = ImageDraw.Draw(canvas)
    right = margin + width + gutter
    y = margin
    for result in results:
        drawing.text((margin, y), f"{result.original.signal.title()}  |  Original", fill="#303030")
        drawing.text((right, y), "Traçado limpo", fill="#303030")
        canvas.paste(Image.fromarray(result.original.image), (margin, y + title))
        canvas.paste(Image.fromarray(result.clean), (right, y + title))
        y += title + result.original.height + gutter
    canvas.save(DESTINATION / "comparison.png")


def _components(mask, connectivity=8):
    """Conta componentes e retorna dimensões e áreas, sem incluir o fundo."""
    _, _, stats, _ = cv2.connectedComponentsWithStats(
        mask.astype(np.uint8), connectivity=connectivity
    )
    return stats[1:].tolist()


def _color_study(result):
    """Compara máscaras pontuais na plotagem e caracteriza o RGB original."""
    x0, y0, x1, y1 = result.plot_bbox
    interior = np.s_[y0:y1, x0:x1]
    image = result.original.image
    rgb = image[interior].astype(np.int16)
    hsv = cv2.cvtColor(image[interior], cv2.COLOR_RGB2HSV)
    hue, saturation, _ = hsv.transpose(2, 0, 1)
    blue_excess = rgb[:, :, 2] - rgb[:, :, :2].max(axis=2)
    masks = {
        "trace": result.trace_mask[interior], "grid": result.grid_mask[interior],
        "rejected_blue": (result.candidate_mask & ~result.trace_mask)[interior],
    }
    thresholds = {f"blue_excess_ge_{level}": blue_excess >= level for level in (1, 2, 8, 22)}
    thresholds["hsv_100_140_s8"] = (hue >= 100) & (hue <= 140) & (saturation >= 8)
    thresholds["saturation_ge_8"] = saturation >= 8
    thresholds["mean_rgb_lt_235"] = rgb.mean(axis=2) < 235
    rgb_values, counts = np.unique(image.reshape(-1, 3), axis=0, return_counts=True)
    levels = np.argsort(-counts, kind="stable")[:5]
    return {
        "unique_rgb": len(counts),
        "most_frequent_rgb": [
            {"rgb": rgb_values[i].tolist(), "pixels": int(counts[i])} for i in levels
        ],
        "hsv_percentiles_5_50_95": {
            name: np.quantile(hsv[mask], [.05, .50, .95], axis=0).round(1).tolist()
            for name, mask in masks.items() if mask.any()
        },
        "thresholds_total_and_overlap_with_final_categories": {
            name: {"pixels": int(mask.sum())} | {
                category: int((mask & reference).sum()) for category, reference in masks.items()
            }
            for name, mask in thresholds.items()
        },
        "components_at_excess_8": {
            str(connectivity): _components(blue_excess >= 8, connectivity)
            for connectivity in (4, 8)
        },
        "pixels_per_trace_column_percentiles_5_50_95": np.quantile(
            masks["trace"].sum(axis=0), [.05, .50, .95]
        ).round(1).tolist(),
    }


def _measure(result, elapsed):
    """Mede suporte geométrico e contagens de decisão, sem inferir precisão oficial."""
    x0, y0, x1, y1 = result.plot_bbox
    trace = result.trace_mask[y0:y1, x0:x1]
    columns = np.flatnonzero(trace.any(axis=0))
    gaps = np.diff(columns) - 1
    ys, xs = np.where(result.trace_mask)
    roi_x, roi_y = result.original.bbox[:2]
    left, top, right, bottom = result.ruler_bbox
    removed_color = result.candidate_mask & ~result.trace_mask
    return {
        "signal": result.original.signal, "position": result.original.position,
        "roi_global_bbox": result.original.bbox, "plot_local_bbox": result.plot_bbox,
        "plot_global_bbox": result.plot_global_bbox, "ruler_local_bbox": result.ruler_bbox,
        "ruler_global_bbox": [left + roi_x, top + roi_y, right + roi_x, bottom + roi_y],
        "plot_extreme_columns_local": [x0, x1 - 1],
        "trace_extent_local_xyxy_inclusive": (
            [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if xs.size else None
        ),
        "trace_columns": int(columns.size), "plot_width": x1 - x0,
        "horizontal_coverage": float(columns.size / (x1 - x0)),
        "max_internal_gap_columns": int(gaps.max(initial=0)),
        "gap_runs": int(np.count_nonzero(gaps)),
        "connections_8_final": len(_components(trace)),
        "components_8_removed_blue": len(_components(removed_color)),
        "parameter_values": asdict(result.parameters), "warnings": result.warnings,
        "color_study": _color_study(result),
        "pixels": {
            name: int(getattr(result, name).sum())
            for name in ("color_mask", "candidate_mask", "grid_mask", "axis_mask",
                         "annotation_mask", "trace_mask", "removed_mask", "ambiguous_mask")
        } | {"removed_blue_components": int(removed_color.sum())},
        "elapsed_ms": {"n": len(elapsed), "min": min(elapsed),
                       "median": median(elapsed), "max": max(elapsed)},
    }


def main():
    """Valida o arquivo de entrada, mede 30 chamadas e grava evidências locais."""
    content = SOURCE.read_bytes()
    digest = sha256(content).hexdigest()
    if digest != FIGURE_SHA256:
        raise ValueError("O SHA-256 de Figure1.png difere do anexo oficial.")
    with Image.open(BytesIO(content)) as image:
        rgb = np.array(image)
    results = []
    measurements = []
    for roi in segment_graphs(rgb):
        result = preprocess_graph(roi)
        elapsed = []
        for _ in range(REPETITIONS):
            start = perf_counter()
            preprocess_graph(roi)
            elapsed.append((perf_counter() - start) * 1000)
        _save_result(result)
        results.append(result)
        measurements.append(_measure(result, elapsed))
    _save_comparison(results)
    metadata = {
        "source_sha256": digest, "coordinates": "base zero; caixas com limites finais exclusivos",
        "warmup_calls_per_signal": 1,
        "overlay_rgb": {"preserved": PRESERVED_COLOR, "removed": REMOVED_COLOR,
                        "ambiguous": AMBIGUOUS_COLOR},
        "results": measurements,
    }
    (DESTINATION / "preprocessing_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(DESTINATION)


if __name__ == "__main__":
    main()
