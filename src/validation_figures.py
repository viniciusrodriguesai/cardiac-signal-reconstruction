"""Produz figuras alinhadas a partir dos intermediários de uma execução."""

from pathlib import Path

from matplotlib.figure import Figure
import numpy as np
from PIL import Image

from src.audio_export import DURATION, PCM_MAX, PCM_MIN


def _load_image(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image)


def _display_name(name: str) -> str:
    return "VSD" if name == "vsd" else name.title()


def save_processing_figures(evidence: Path, results: list[dict]) -> None:
    """Compara separação de elementos, filtros, trajetórias e PCM dos três painéis."""
    overview = Figure(figsize=(18, 7.8), layout="constrained")
    axes = overview.subplots(3, 5, sharex=False, width_ratios=(1, 1, 1, 1, 1.12))
    for axis, title in zip(axes[0], ("ROI original", "Traçado limpo", "Magnitude de Sobel",
                                    "Trajetória sobre a máscara", "Forma de onda PCM"), strict=True):
        axis.set_title(title, fontsize=12)

    details = Figure(figsize=(15, 7.2), layout="constrained")
    detail_axes = details.subplots(3, 4)
    for axis, title in zip(detail_axes[0], ("Grade / eixos / anotações", "Gaussiano, σ = 0,55 px",
                                           "Sobel Gx", "Sobel Gy"), strict=True):
        axis.set_title(title, fontsize=12)

    for row, item in enumerate(results):
        name = item["signal"]
        directory = evidence / name
        x0, y0, _, _ = item["plot_bbox"]
        original = _load_image(directory / "roi.png")
        clean = _load_image(directory / "clean.png")
        with np.load(directory / "raster.npz", allow_pickle=False) as raster:
            _plot_rasters(axes[row], detail_axes[row], original, clean, raster)
        for group in (axes[row, :4], detail_axes[row]):
            for axis in group:
                axis.set_xticks([])
                axis.set_yticks([])
                for spine in axis.spines.values():
                    spine.set_color("0.84")
            group[0].set_ylabel(_display_name(name), fontsize=12, fontweight="bold")

        with np.load(directory / "trajectory.npz", allow_pickle=False) as path:
            x = path["x_local"] + x0
            y = path["y_local"] + y0
            axes[row, 3].plot(x, y, color="#dc542a", linewidth=0.75, label="Trajetória")
            ambiguous = path["ambiguous"]
            axes[row, 3].scatter(x[ambiguous], y[ambiguous],
                                 s=13, facecolors="none", edgecolors="#182553", linewidths=0.8,
                                 label="Coluna ambígua", zorder=3)
            if row == 0:
                axes[row, 3].legend(loc="upper right", fontsize=7)
        with (
            np.load(directory / "resampled_5000hz.npz", allow_pickle=False) as sampled,
            np.load(directory / "pcm.npz", allow_pickle=False) as pcm,
        ):
            times_ms = 1000 * sampled["time_relative_seconds"]
            axes[row, 4].plot(times_ms, pcm["decoded_pcm16"], color="#174875", linewidth=0.8)
        axes[row, 4].set(xlim=(0, 1000 * DURATION), ylim=(PCM_MIN, PCM_MAX), ylabel="Código PCM")
        axes[row, 4].grid(alpha=0.22)
    axes[-1, 4].set_xlabel("Tempo relativo (ms)")
    details.supxlabel("Máscaras de remoção: grade em azul, eixos e escalas em cinza, anotações em laranja.")
    overview.savefig(evidence / "processing_overview.png", dpi=300)
    details.savefig(evidence / "masks_and_filters.png", dpi=240)


def _plot_rasters(axes, details, original, clean, raster) -> None:
    axes[0].imshow(original, interpolation="nearest")
    axes[1].imshow(clean, interpolation="nearest")
    axes[2].imshow(raster["sobel_magnitude"], cmap="gray_r", vmin=0, vmax=4.0,
                   interpolation="nearest")
    selection = raster["trace_mask"]
    axes[3].imshow(selection, cmap="gray_r", interpolation="nearest")
    height, width = selection.shape
    axes[3].set(xlim=(-0.5, width - 0.5), ylim=(height - 0.5, -0.5))

    removed = np.full_like(original, 255)
    for key, color in (("grid_mask", (67, 120, 170)), ("axis_mask", (82, 82, 82)),
                       ("annotation_mask", (205, 84, 27))):
        removed[raster[key]] = color
    details[0].imshow(removed, interpolation="nearest")
    details[1].imshow(raster["gaussian"], cmap="gray_r", vmin=0, vmax=1, interpolation="nearest")
    for axis, key in zip(details[2:], ("sobel_gx", "sobel_gy"), strict=True):
        axis.imshow(raster[key], cmap="RdBu_r", vmin=-4, vmax=4, interpolation="nearest")


def save_calibration_figure(evidence: Path, results: list[dict]) -> None:
    """Mostra as leituras nas réguas originais e os resíduos da relação afim."""
    figure = Figure(figsize=(13, 7), layout="constrained")
    sections = figure.subplots(3, 2, width_ratios=(2.7, 1))
    for row, item in enumerate(results):
        ruler, residual = sections[row]
        image = _load_image(evidence / item["signal"] / "time_ruler.png")
        upper, lower = item["ocr_text_rows"]
        roi_x = item["roi_bbox"][0]
        ruler.imshow(image, interpolation="nearest", aspect="auto")
        ruler.set(ylim=(lower + 9, upper - 2), xlim=(-12, image.shape[1] + 12))
        ruler.set_ylabel(_display_name(item["signal"]), fontweight="bold")
        ruler.set_xticks([])
        ruler.set_yticks([])
        for marker in item["ocr_markers"]:
            x = marker["x"] - roi_x
            ruler.axvline(x, color="#41759f", linewidth=0.6, alpha=0.55)
            reading = marker["selected"]
            if reading:
                left, right = reading["glyph_edges"][0], reading["glyph_edges"][-1]
                ruler.hlines(lower + 0.5, left, right, colors="#d25a35", linewidth=1.1)
                ruler.text(x, lower + 5.6, reading["text"], fontsize=8, ha="center",
                           va="center", color="#19466d")
                residual.scatter(marker["x"], 1e3 * marker["residual_seconds"], color="#19466d", s=15)
        residual.axhline(0, color="0.6", linewidth=0.9)
        residual.set(ylim=(-0.85, 0.85), ylabel="Resíduo (ms)")
        residual.grid(alpha=0.22)
    sections[0, 0].set_title("Régua RGB, marcas da grade e leituras aceitas")
    sections[0, 1].set_title("Rótulo − tempo ajustado")
    sections[-1, 1].set_xlabel("Coluna na figura (px)")
    figure.savefig(evidence / "time_calibration.png", dpi=240)
