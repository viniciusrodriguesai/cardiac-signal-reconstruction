"""Exporta candidatos de trajetória dos painéis oficiais para inspeção local.

Este experimento não atribui segundos às coordenadas: os números da régua
precisam de leitura automática confiável antes da reamostragem oficial.
"""

import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from src.preprocessing import preprocess_graph
from src.segmentation import segment_graphs
from src.signal_extraction import extract_waveform


ROOT = Path(__file__).resolve().parents[1]
IMAGE_PATH = ROOT / "data" / "raw" / "Figure1.png"
OUTPUT = ROOT / "outputs" / "intermediate" / "signal_extraction"
WAVEFORMS = ROOT / "outputs" / "waveforms"


def _dark_text_runs(ruler: np.ndarray) -> list[tuple[int, int]]:
    """Localiza grupos horizontais escuros na régua por projeção binária."""
    dark = np.min(ruler, axis=2) < 150
    active = dark.any(axis=0)
    edges = np.flatnonzero(np.diff(np.r_[False, active, False].astype(np.int8)))
    return [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2], strict=True)]


def run() -> dict:
    """Executa a extração espacial e grava arrays e diagnósticos por painel."""
    if not IMAGE_PATH.exists():
        raise FileNotFoundError(f"Imagem oficial ausente: {IMAGE_PATH}")
    image = np.asarray(Image.open(IMAGE_PATH).convert("RGB"))
    started = time.perf_counter()
    results = []
    for panel in segment_graphs(image):
        graph = preprocess_graph(panel)
        x0, y0, x1, y1 = graph.plot_bbox
        mask = graph.trace_mask[y0:y1, x0:x1].copy()
        # A linha com maior suporte é estimada dos pixels da máscara desta ROI.
        baseline = int(np.argmax(mask.sum(axis=1)))
        extraction = extract_waveform(mask, baseline, global_y0=panel.bbox[1] + y0)
        result_dir = OUTPUT / panel.signal
        waveform_dir = WAVEFORMS / panel.signal
        result_dir.mkdir(parents=True, exist_ok=True)
        waveform_dir.mkdir(parents=True, exist_ok=True)

        np.savez_compressed(
            waveform_dir / "extracted_pixel_coordinates.npz",
            x_local=extraction.x_local,
            y_local=extraction.y_local,
            y_global=extraction.y_global,
            amplitude_pixels=extraction.amplitude_pixels,
            observed=extraction.observed,
            interpolated=extraction.interpolated,
            ambiguous=extraction.ambiguous,
            candidate_count=extraction.candidate_count,
            candidate_min_y=extraction.candidate_min_y,
            candidate_max_y=extraction.candidate_max_y,
        )
        np.save(result_dir / "trace_mask.npy", mask)
        np.save(result_dir / "amplitude_pixels.npy", extraction.amplitude_pixels)
        Image.fromarray(graph.ruler_image).save(result_dir / "time_ruler.png")
        Image.fromarray(graph.ambiguous_mask.astype(np.uint8) * 255).save(
            result_dir / "preprocessing_ambiguity.png"
        )

        fig, ax = plt.subplots(figsize=(14, 4))
        ax.imshow(mask, cmap="gray_r", interpolation="nearest")
        ax.plot(extraction.x_local, extraction.y_local, color="red", linewidth=0.8)
        ambiguous = extraction.ambiguous
        ax.scatter(extraction.x_local[ambiguous], extraction.y_local[ambiguous],
                   color="orange", s=8, label="coluna com múltiplas faixas")
        ax.set(title=f"{panel.signal}: trajetória espacial; tempo ainda sem calibração",
               xlabel="x local (pixel)", ylabel="y local (pixel)")
        ax.legend(loc="best")
        fig.tight_layout()
        fig.savefig(result_dir / "trajectory_overlay.png", dpi=150)
        plt.close(fig)

        group_runs = _dark_text_runs(graph.ruler_image)
        results.append({
            "signal": panel.signal,
            "roi_global_bbox_xyxy": list(panel.bbox),
            "plot_local_bbox_xyxy": list(graph.plot_bbox),
            "plot_global_bbox_xyxy": list(graph.plot_global_bbox),
            "plot_shape_yx": list(mask.shape),
            "trace_pixels": int(mask.sum()),
            "occupied_columns": int(extraction.observed.sum()),
            "missing_columns": int((~extraction.observed).sum()),
            "short_gaps_interpolated": int(extraction.interpolated.sum()),
            "ambiguous_columns": int(extraction.ambiguous.sum()),
            "maximum_bands_in_column": int(extraction.candidate_count.max()),
            "median_trace_pixels_per_column": float(np.median(mask.sum(axis=0))),
            "baseline_local_y": baseline,
            "time_label_dark_projection_runs_local_x": [list(run) for run in group_runs],
            "time_calibration": {
                "status": "not_calibrated",
                "reason": "No local non-AI OCR engine was available; numeric labels were not substituted from reference values.",
                "seconds_per_pixel": None,
                "duration_seconds": None,
            },
            "resampling": {"status": "not_run_without_time_calibration", "sample_rate_hz": 5000},
            "warning": "Amplitude is relative pixel displacement; this is not a recovered acoustic waveform.",
        })
    metadata = {
        "source_shape_yxc": list(image.shape),
        "source_pixel_sha256": __import__("hashlib").sha256(IMAGE_PATH.read_bytes()).hexdigest(),
        "coordinates": "base zero; y grows down; boxes have exclusive ends",
        "amplitude": "baseline_y - y, in pixel-relative units",
        "algorithm": "vertical connected bands with deterministic continuity path; short internal gaps up to 2 columns only",
        "elapsed_seconds": time.perf_counter() - started,
        "results": results,
        "limitations": [
            "The Figure1 pixel raster limits resolvable temporal detail.",
            "A 5000 Hz output grid cannot restore missing image information.",
            "No official signal was resampled because absolute time labels were not confidently read.",
            "No medical diagnostic use; original recording is not available for acoustic error measurement.",
        ],
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "signal_extraction_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
