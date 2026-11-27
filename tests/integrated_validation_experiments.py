"""Compara execuções integradas e avalia, separadamente, a escala vertical da figura."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image

from src.audio_export import compute_shared_gain, quantize_pcm16
from src.pipeline import EVIDENCE_DIR


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _compare_arrays(first: Path, second: Path, keys: dict | None = None) -> None:
    with np.load(first, allow_pickle=False) as a, np.load(second, allow_pickle=False) as b:
        pairs = keys.items() if keys else ((key, key) for key in b.files)
        for first_key, second_key in pairs:
            np.testing.assert_array_equal(a[first_key], b[second_key],
                                          err_msg=f"{first.name}: {first_key} × {second_key}")


def _image(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image)


def _vertical_fit(grid: np.ndarray, trace: np.ndarray, origin_y: int) -> dict:
    """Detecta as linhas e ajusta os valores lidos visualmente para a auditoria."""
    visible = (~trace).sum(axis=1)
    votes = grid.sum(axis=1)
    support = votes / np.maximum(visible, 1)
    rows = np.flatnonzero((support > 0.7) & (votes > 0.1 * grid.shape[1]))
    bands = np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)
    # As sete marcações centrais foram lidas na imagem. Nenhuma coordenada foi fornecida ao ajuste.
    labels = np.arange(75, -76, -25)
    if len(bands) != labels.size:
        raise ValueError(f"Esperadas sete linhas horizontais centrais, encontradas {len(bands)}.")
    rows_y = np.array([np.average(band, weights=support[band]) + origin_y for band in bands])
    slope, zero_y = np.polyfit(labels, rows_y, 1)
    if slope >= 0:
        raise ValueError("A escala da amplitude deve decrescer em y.")
    residuals_px = rows_y - (slope * labels + zero_y)
    return {
        "visual_labels_percent": labels.tolist(), "detected_rows_global_y": rows_y.tolist(),
        "zero_line_center_global_y": float(rows_y[3]),
        "zero_fit_global_y": float(zero_y), "pixels_per_25_percent": float(-slope * 25),
        "percentage_points_per_pixel": float(-1 / slope),
        "max_fit_residual_px": float(np.max(np.abs(residuals_px))),
    }


def compare(first: Path, second: Path, reference: Path) -> dict:
    """Confronta saídas limpas entre si e as Etapas 4–8 preservadas localmente."""
    ref_pre = reference / "intermediate/preprocessing"
    ref_time = reference / "intermediate/time_calibration"
    evidence_a, evidence_b = first / EVIDENCE_DIR, second / EVIDENCE_DIR
    a, b = (_json(path / "metadata.json") for path in (evidence_a, evidence_b))
    for key in ("source_sha256", "gain_codes_per_pixel", "results"):
        assert a[key] == b[key], key
    preprocessing_ref = _json(ref_pre / "preprocessing_metadata.json")["results"]
    time_ref = _json(ref_time / "time_calibration_metadata.json")["results"]
    analyses = []
    alternatives = []
    originals = []
    for item, before_pre, before_time in zip(a["results"], preprocessing_ref, time_ref, strict=True):
        name = item["signal"]
        paths = [root / "audio" / f"{name}.wav" for root in (reference, first, second)]
        wav_ref, wav_a, wav_b = [path.read_bytes() for path in paths]
        raw_pcm = np.frombuffer(wav_a, dtype="<i2", offset=44)
        previous_pcm = np.frombuffer(wav_ref, dtype="<i2", offset=44)
        assert wav_ref == wav_a == wav_b, name
        panel_a, panel_b = evidence_a / name, evidence_b / name
        assert item["roi_bbox"] == before_pre["roi_global_bbox"]
        assert item["plot_bbox"] == before_pre["plot_local_bbox"]
        assert item["axis"] == before_time["axis"]
        assert [m["selected"] for m in item["ocr_markers"]] == [m["selected"] for m in before_time["markers"]]
        for artifact in ("raster.npz", "trajectory.npz", "resampled_5000hz.npz", "pcm.npz"):
            _compare_arrays(panel_a / artifact, panel_b / artifact)
        _compare_arrays(panel_a / "resampled_5000hz.npz",
                        reference / "waveforms" / name / "resampled_5000hz.npz")
        _compare_arrays(panel_a / "trajectory.npz",
                        reference / "waveforms" / name / "extracted_pixel_coordinates.npz")
        _compare_arrays(panel_a / "raster.npz",
                        reference / "intermediate/filtering" / name / "gauss_3x3_055/response.npz",
                        {"gaussian": "gaussian", "sobel_gx": "gx", "sobel_gy": "gy",
                         "sobel_magnitude": "magnitude", "sobel_orientation": "orientation"})
        for artifact in ("clean.png", "time_ruler.png", "without_grid.png"):
            np.testing.assert_array_equal(_image(panel_a / artifact), _image(ref_pre / name / artifact))
        np.testing.assert_array_equal(_image(panel_a / "roi.png"),
                                      _image(reference / "intermediate/segmentation" / f"{name}_roi.png"))

        x0, y0, x1, y1 = item["plot_bbox"]
        plot = np.s_[y0:y1, x0:x1]
        for_mask = ("trace_mask", "grid_mask", "axis_mask", "annotation_mask", "removed_mask", "ambiguous_mask")
        with np.load(panel_a / "raster.npz") as raster:
            for key in for_mask:
                np.testing.assert_array_equal(raster[key], _image(ref_pre / name / f"{key}.png") > 0)
            scale = _vertical_fit(raster["grid_mask"][plot], raster["trace_mask"][plot],
                                  item["plot_global_bbox"][1])
            raster_y = np.nonzero(raster["trace_mask"][plot])[0]
        with np.load(panel_a / "trajectory.npz") as trajectory:
            trace_y = trajectory["y_local"]
        with np.load(panel_a / "resampled_5000hz.npz") as samples:
            values = samples["amplitude_pixels"]
        offset = scale["zero_fit_global_y"] - item["baseline_global_y"]
        alternate = scale["percentage_points_per_pixel"] * (values + offset)
        originals.append(raw_pcm)
        alternatives.append(alternate)
        analyses.append({
            "signal": name, "wav_sha256_before": sha256(wav_ref).hexdigest(),
            "wav_sha256_after": sha256(wav_a).hexdigest(),
            "pcm_frames_changed": int(np.count_nonzero(raw_pcm != previous_pcm)),
            "vertical": {
                **scale, "baseline_global_y": item["baseline_global_y"], "zero_offset_px": offset,
                "counterfactual_min_percent": float(alternate.min()),
                "counterfactual_max_percent": float(alternate.max()),
                "counterfactual_rms_percent": float(np.sqrt(np.mean(alternate**2))),
                "counterfactual_mean_percent": float(alternate.mean()),
                "sign_changed_excluding_zeros": int(np.count_nonzero(values * alternate < 0)),
            },
            "raster_y_range_plot_px": [int(raster_y.min()), int(raster_y.max())],
            "trajectory_y_range_plot_px": [float(np.nanmin(trace_y)), float(np.nanmax(trace_y))],
            "resampled_amplitude_range_px": [float(values.min()), float(values.max())],
        })
    relative_gain = compute_shared_gain(*alternatives)
    for item, values, previous in zip(analyses, alternatives, originals, strict=True):
        codes, saturation = quantize_pcm16(values, relative_gain)
        item["vertical"].update(
            pcm_changed_if_percent=int(np.count_nonzero(codes != previous)),
            pcm_rms_if_percent=float(np.sqrt(np.mean(codes.astype(np.float64)**2))),
            saturated_if_percent=saturation,
        )

    return {
        "matches_reference_and_repeat": True, "vertical_counterfactual_gain_codes_per_percent": relative_gain,
        "vertical_method": "Linhas detectadas por projeção da grade descontando o azul. "
                           "Rótulos percentuais lidos da imagem, apenas na auditoria.",
        "executions": [{"elapsed_before_publication_seconds": run["elapsed_seconds"],
                        "stage_seconds": run["stage_seconds"]} for run in (a, b)],
        "results": analyses,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=Path, required=True)
    parser.add_argument("--second", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.first, args.second, args.reference)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    print(args.output)
