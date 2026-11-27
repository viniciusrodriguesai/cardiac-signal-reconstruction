"""Gera evidências locais da calibração sem repetir a extração espacial."""

import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw

from src.decimal_recognition import SYMBOLS, glyph_references
from src.signal_extraction import resample_calibrated_waveform
from src.time_calibration import AxisCalibration, calibrate_time_ruler
from tests.signal_extraction_experiments import IMAGE_PATH, OUTPUT, WAVEFORMS


CALIBRATION_OUTPUT = OUTPUT.parent / "time_calibration"
PREPROCESSING = OUTPUT.parent / "preprocessing"
SAMPLE_RATE = 5000
EDGE_HOLD_PIXELS = 2.0


def _read_panel(source: dict, font_path: str | None) -> tuple:
    name = source["signal"]
    ruler = np.asarray(Image.open(OUTPUT / name / "time_ruler.png").convert("RGB"))
    grid = np.asarray(Image.open(PREPROCESSING / name / "grid_mask.png").convert("L")) > 0
    x_origin = source["roi_global_bbox_xyxy"][0]
    plot_box = tuple(source["plot_local_bbox_xyxy"])
    axis = calibrate_time_ruler(ruler, grid, plot_box, global_x0=x_origin, font_path=font_path)
    with np.load(WAVEFORMS / name / "extracted_pixel_coordinates.npz") as stored:
        trace = dict(stored)
    if (tuple(grid.shape) != (source["roi_global_bbox_xyxy"][3] - source["roi_global_bbox_xyxy"][1],
                             source["roi_global_bbox_xyxy"][2] - x_origin)
            or not np.array_equal(trace["x_local"], np.arange(plot_box[2] - plot_box[0]))):
        raise ValueError(f"Os intermediários de {name} têm dimensões incompatíveis.")
    pixels = trace["x_local"] + source["plot_global_bbox_xyxy"][0]
    sampled = resample_calibrated_waveform(
        pixels, trace["amplitude_pixels"], axis.calibration,
        sample_rate=SAMPLE_RATE, edge_hold_pixels=EDGE_HOLD_PIXELS,
    )
    return name, ruler, axis, pixels, trace, sampled


def _save_templates(directory: Path, font_path: str | None) -> str:
    font, models, _ = glyph_references(font_path)
    np.savez_compressed(directory / "glyph_templates.npz", symbols=list(SYMBOLS), masks=models)
    width = models.shape[2]
    sheet = Image.new("L", (width * len(SYMBOLS), models.shape[1] + 15), 255)
    draw = ImageDraw.Draw(sheet)
    for index, (symbol, model) in enumerate(zip(SYMBOLS, models, strict=True)):
        tile = Image.fromarray(np.round(255 * (1 - model)).astype(np.uint8))
        sheet.paste(tile, (index * width, 0))
        draw.text((index * width + width // 2, tile.height), symbol, fill=0)
    sheet.save(directory / "glyph_templates.png")
    return font


def _save_ruler(directory: Path, ruler: np.ndarray, axis: AxisCalibration) -> None:
    source = Image.fromarray(ruler)
    source.resize((source.width * 4, source.height * 4), Image.Resampling.NEAREST).save(
        directory / "ruler_rgb_4x.png"
    )
    top, bottom = axis.text_rows
    zoom = 7
    rows = [reading for reading in axis.selected if reading]
    sheet = Image.new("RGB", (370, (zoom * (bottom - top + 2) + 4) * len(rows)), "white")
    draw = ImageDraw.Draw(sheet)
    for row, reading in enumerate(rows):
        y = row * (zoom * (bottom - top + 2) + 4)
        left, right = reading.glyph_edges[0], reading.glyph_edges[-1]
        crop = source.crop((left, top - 1, right, bottom + 1))
        tile = crop.resize((crop.width * zoom, crop.height * zoom), Image.Resampling.NEAREST)
        sheet.paste(tile, (0, y))
        for x, char in zip(reading.glyph_edges[:-1], reading.text, strict=True):
            cut = (x - left) * zoom
            draw.line((cut, y, cut, y + tile.height), fill="crimson")
            draw.text((cut + 2, y + 2), char, fill="navy")
        draw.text((250, y + 6), reading.text, fill="black")
    sheet.save(directory / "segmented_characters.png")


def _save_calibration_plot(directory: Path, name: str, axis: AxisCalibration) -> None:
    fig, (fit, residual) = plt.subplots(2, 1, figsize=(10, 5.8), sharex=True)
    calibration = axis.calibration
    endpoints = [calibration.x0, calibration.x1]
    fit.plot(endpoints, calibration.time_at(np.array(endpoints)), color="0.5", label="Relação afim")
    for marker, reading, error in zip(axis.markers, axis.selected, axis.residual_seconds, strict=True):
        if reading is None:
            continue
        label = float(reading.text.replace(",", "."))
        fit.scatter(marker.x, label, color="tab:blue", s=18)
        fit.annotate(reading.text, (marker.x, label), xytext=(-9, 9), textcoords="offset points", fontsize=7)
        residual.scatter(marker.x, error * 1e3, color="tab:blue", s=18)
    title = name.upper() if name == "vsd" else name.title()
    fit.set(title=f"{title} · calibração temporal", ylabel="Tempo (s)")
    fit.legend(loc="upper left")
    residual.axhline(0, color="0.65", linewidth=1)
    residual.set(xlabel="x global (pixel)", ylabel="Resíduo (ms)")
    residual.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(directory / "time_calibration.png", dpi=150)
    plt.close(fig)


def _plot_series(ax, name: str, trace: dict, sampled) -> None:
    ax.plot(sampled.times, sampled.values, label="5.000 Hz", color="tab:blue", linewidth=0.9)
    ax.scatter(sampled.pixel_times, trace["amplitude_pixels"], label="Trajetória raster",
               color="0.3", s=2, alpha=0.65)
    ambiguous = trace["ambiguous"]
    ax.scatter(sampled.pixel_times[ambiguous], trace["amplitude_pixels"][ambiguous],
               label="Coluna ambígua", color="tab:orange", s=14)
    held = sampled.boundary_held
    ax.scatter(sampled.times[held], sampled.values[held], label="Estimativa de borda",
               color="tab:red", s=17)
    ax.set(title=name.upper() if name == "vsd" else name.title(), ylabel="Amplitude (px)")
    ax.set_xlim(0, sampled.times.size / SAMPLE_RATE)
    ax.grid(alpha=0.2)


def _save_panel(panel: tuple) -> dict:
    name, ruler, axis, pixels, trace, sampled = panel
    directory = CALIBRATION_OUTPUT / name
    directory.mkdir(exist_ok=True)
    _save_ruler(directory, ruler, axis)
    _save_calibration_plot(directory, name, axis)
    cal = axis.calibration
    times = sampled.pixel_times
    np.savez_compressed(
        WAVEFORMS / name / "extracted_time_series.npz", **trace,
        x_global=pixels, time_relative_seconds=times, time_absolute_seconds=times + cal.t0,
    )
    np.savez_compressed(
        WAVEFORMS / name / "resampled_5000hz.npz",
        time_relative_seconds=sampled.times, time_absolute_seconds=cal.t0 + sampled.times,
        amplitude_pixels=sampled.values, boundary_held=sampled.boundary_held,
        sample_rate_hz=SAMPLE_RATE, duration_seconds=cal.duration,
    )
    markers = []
    for marker, reading, residual in zip(axis.markers, axis.selected, axis.residual_seconds, strict=True):
        margin = marker.readings[1].error - marker.readings[0].error if len(marker.readings) > 1 else None
        markers.append({
            **asdict(marker),
            "selected": asdict(reading) if reading else None,
            "selected_rank": marker.readings.index(reading) + 1 if reading else None,
            "primary_error_margin": margin,
            "residual_seconds": residual,
        })
    residuals = np.array([r for r in axis.residual_seconds if r is not None])
    available = np.isfinite(trace["amplitude_pixels"])
    return {
        "signal": name, "axis": asdict(cal), "seconds_per_pixel": cal.seconds_per_pixel,
        "duration_seconds": cal.duration, "text_rows_local": axis.text_rows, "markers": markers,
        "max_abs_residual_seconds": np.max(np.abs(residuals)).item(),
        "rmse_residual_seconds": np.sqrt(np.mean(residuals**2)).item(),
        "sample_rate_hz": SAMPLE_RATE, "sample_count": sampled.times.size,
        "last_sample_seconds_relative": sampled.times[-1].item(),
        "sampled_amplitude_range_px": [sampled.values.min().item(), sampled.values.max().item()],
        "raster_amplitude_range_px": [trace["amplitude_pixels"][available].min().item(),
                                      trace["amplitude_pixels"][available].max().item()],
        "raster_relative_support_seconds": times[available][[0, -1]].tolist(),
        "interpolated_raster_columns": np.flatnonzero(trace["interpolated"]).tolist(),
        "ambiguous_raster_columns": np.flatnonzero(trace["ambiguous"]).tolist(),
        "missing_raster_columns": np.flatnonzero(~available).tolist(),
        "boundary_hold_sample_indices": np.flatnonzero(sampled.boundary_held).tolist(),
        "nonfinite_output_samples": int((~np.isfinite(sampled.values)).sum()),
    }


def run(font_path: str | None = None) -> dict:
    """Reúne insumos locais, valida os três painéis e grava as evidências."""
    started = perf_counter()
    source = json.loads((OUTPUT / "signal_extraction_metadata.json").read_text(encoding="utf-8"))
    image_hash = sha256(IMAGE_PATH.read_bytes()).hexdigest()
    if image_hash != source["source_pixel_sha256"]:
        raise ValueError("A Figure1.png difere da imagem usada na extração espacial.")
    panels = [_read_panel(item, font_path) for item in source["results"]]
    CALIBRATION_OUTPUT.mkdir(parents=True, exist_ok=True)
    font = _save_templates(CALIBRATION_OUTPUT, font_path)
    results = [_save_panel(panel) for panel in panels]
    fig, axes = plt.subplots(len(panels), 1, figsize=(12, 8), sharex=True, sharey=True)
    for ax, (name, _, _, _, trace, sampled) in zip(axes, panels, strict=True):
        _plot_series(ax, name, trace, sampled)
    axes[0].legend(loc="upper right", ncols=2)
    axes[-1].set_xlabel("Tempo relativo (s)")
    fig.tight_layout()
    fig.savefig(CALIBRATION_OUTPUT / "waveform_comparison.png", dpi=160)
    plt.close(fig)
    metadata = {
        "source_sha256": image_hash, "font": font,
        "boundary_hold_max_pixels": EDGE_HOLD_PIXELS,
        "elapsed_seconds": perf_counter() - started, "results": results,
    }
    path = CALIBRATION_OUTPUT / "time_calibration_metadata.json"
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", help="arquivo TTF alternativo com dígitos tabulares")
    arguments = parser.parse_args()
    for result in run(arguments.font)["results"]:
        print(f"{result['signal']}: {result['duration_seconds']:.3f} s, "
              f"{result['sample_count']} amostras a {SAMPLE_RATE} Hz")
