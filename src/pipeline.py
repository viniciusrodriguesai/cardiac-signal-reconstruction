"""Executa a reconstrução da Figure1 e publica somente resultados verificados."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from shutil import rmtree
from tempfile import mkdtemp
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

from src.audio_export import (
    SAMPLE_RATE, compute_quantization_metrics, compute_shared_gain, export_wav,
    quantize_pcm16, validate_audio_signal, validate_wav,
)
from src.filtering import gaussian_filter, sobel_filter
from src.preprocessing import preprocess_graph
from src.segmentation import SIGNAL_NAMES, segment_graphs
from src.signal_extraction import extract_waveform, resample_calibrated_waveform
from src.time_calibration import calibrate_time_ruler
from src.validation_figures import save_calibration_figure, save_processing_figures


EVIDENCE_DIR = Path("intermediate/integrated_validation")
GAUSSIAN_SIZE = 3
GAUSSIAN_SIGMA = 0.55
EDGE_HOLD_PIXELS = 2.0


class PipelineError(RuntimeError):
    """Identifica a etapa que impediu a reconstrução."""


class _PublicationError(PipelineError):
    """Informa onde recuperar cópias se a restauração falhar."""


@contextmanager
def _stage(name: str, timings: dict, progress: Callable[[str], None] | None) -> Iterator[None]:
    if progress is not None:
        progress(name)
    start = perf_counter()
    try:
        yield
    except (OSError, ValueError, TypeError, RuntimeError, OverflowError, Image.DecompressionBombError) as error:
        raise PipelineError(f"{name}: {error}") from error
    finally:
        timings[name] = perf_counter() - start


def _publish(staging: Path, root: Path) -> None:
    """Preserva os arquivos anteriores até que as três saídas estejam prontas."""
    lock = root / ".reconstruction-publishing"
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise ValueError(f"Publicação já iniciada neste diretório: {lock}") from error
    try:
        _replace_outputs(staging, root)
    finally:
        lock.rmdir()


def _replace_outputs(staging: Path, root: Path) -> None:
    """Substitui apenas as saídas gerenciadas e restaura os destinos em caso de erro."""
    targets = [Path("audio") / f"{name}.wav" for name in SIGNAL_NAMES] + [EVIDENCE_DIR]
    backup = staging / "previous"
    backup.mkdir()
    installed: list[Path] = []
    moved: list[tuple[Path, Path]] = []
    for relative in targets:
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or (target.exists() and target.is_dir() != (relative == EVIDENCE_DIR)):
            raise ValueError(f"Destino incompatível: {target}")
    try:
        for index, relative in enumerate(targets):
            target = root / relative
            if target.exists():
                previous = backup / str(index)
                target.replace(previous)
                moved.append((previous, target))
            (staging / relative).replace(target)
            installed.append(relative)
    except OSError:
        try:
            for relative in reversed(installed):
                (root / relative).replace(staging / relative)
            for previous, target in reversed(moved):
                previous.replace(target)
        except OSError as error:
            raise _PublicationError(f"Falha na restauração. Cópias de recuperação em {backup}.") from error
        raise


def _save_graph_images(directory: Path, graph) -> None:
    """Grava os rasters em suas coordenadas originais, sem interpolação."""
    without_grid = graph.original.image.copy()
    without_grid[graph.grid_mask] = 255
    for name, image in {
        "roi": graph.original.image, "without_grid": without_grid,
        "clean": graph.clean, "time_ruler": graph.ruler_image,
    }.items():
        Image.fromarray(image).save(directory / f"{name}.png")


def _save_roi_overview(evidence: Path, raw: bytes, rois: tuple) -> None:
    (evidence / "original.png").write_bytes(raw)
    with Image.open(BytesIO(raw)) as source:
        marked = source.convert("RGB")
    draw = ImageDraw.Draw(marked)
    for roi in rois:
        x0, y0, x1, y1 = roi.bbox
        draw.rectangle((x0, y0, x1 - 1, y1 - 1), outline="#ce3c2b", width=2)
        draw.text((x0 + 4, y0 + 4), roi.signal.upper(), fill="#ce3c2b", stroke_width=1,
                  stroke_fill="white")
    marked.save(evidence / "detected_rois.png")


def _process_panel(roi, evidence: Path, font_path: str | None, timings: dict, progress) -> tuple:
    name = roi.signal
    with _stage(f"{name}: plotagem, grade, eixos, anotações e régua", timings, progress):
        graph = preprocess_graph(roi)
        x0, y0, x1, y1 = graph.plot_bbox
        mask = graph.trace_mask[y0:y1, x0:x1]

    with _stage(f"{name}: Gaussiano e Sobel", timings, progress):
        gaussian = gaussian_filter(graph.trace_mask, GAUSSIAN_SIZE, GAUSSIAN_SIGMA)
        sobel = sobel_filter(gaussian)
        lost = int(np.count_nonzero(graph.trace_mask & (gaussian < 0.5)))
        added = int(np.count_nonzero(~graph.trace_mask & (gaussian >= 0.5)))
        if lost or added or not np.any(sobel.magnitude):
            raise ValueError("O filtro não manteve o suporte esperado ou não encontrou gradientes.")

    with _stage(f"{name}: reconhecimento e calibração temporal", timings, progress):
        axis = calibrate_time_ruler(graph.ruler_image, graph.grid_mask, graph.plot_bbox,
                                    global_x0=roi.bbox[0], font_path=font_path)
        calibration = axis.calibration
        markers = [
            {**asdict(marker), "selected": asdict(reading) if reading else None,
             "residual_seconds": residual}
            for marker, reading, residual in zip(axis.markers, axis.selected, axis.residual_seconds,
                                                  strict=True)
        ]
        residuals = [r for r in axis.residual_seconds if r is not None]

    with _stage(f"{name}: extração e reamostragem", timings, progress):
        if not mask.any():
            raise ValueError("A máscara de plotagem não contém traçado.")
        baseline = int(np.argmax(mask.sum(axis=1)))
        trace = extract_waveform(mask, baseline, global_y0=roi.bbox[1] + y0)
        global_x = trace.x_local + roi.bbox[0] + x0
        sampled = resample_calibrated_waveform(
            global_x, trace.amplitude_pixels, calibration, sample_rate=SAMPLE_RATE,
            edge_hold_pixels=EDGE_HOLD_PIXELS,
        )
        validate_audio_signal(sampled.values, SAMPLE_RATE, calibration.duration)
        # Mede a distância vertical ao suporte do raster na mesma coluna.
        distances = [
            np.min(np.abs(np.flatnonzero(mask[:, x]) - trace.y_local[x]))
            for x in np.flatnonzero(trace.observed)
        ]

    with _stage(f"{name}: evidências da imagem e da trajetória", timings, progress):
        directory = evidence / name
        directory.mkdir()
        _save_graph_images(directory, graph)
        np.savez_compressed(
            directory / "raster.npz", trace_mask=graph.trace_mask, grid_mask=graph.grid_mask,
            axis_mask=graph.axis_mask, annotation_mask=graph.annotation_mask,
            removed_mask=graph.removed_mask, ambiguous_mask=graph.ambiguous_mask,
            gaussian=gaussian, sobel_gx=sobel.gx, sobel_gy=sobel.gy,
            sobel_magnitude=sobel.magnitude, sobel_orientation=sobel.orientation,
        )
        np.savez_compressed(
            directory / "trajectory.npz", **vars(trace), x_global=global_x,
            pixel_times_seconds=sampled.pixel_times,
        )
        np.savez_compressed(
            directory / "resampled_5000hz.npz", amplitude_pixels=sampled.values,
            time_relative_seconds=sampled.times, time_absolute_seconds=calibration.t0 + sampled.times,
            boundary_held=sampled.boundary_held, sample_rate_hz=SAMPLE_RATE,
            duration_seconds=calibration.duration,
        )
    result = {
        "signal": name, "roi_bbox": roi.bbox, "plot_bbox": graph.plot_bbox,
        "plot_global_bbox": graph.plot_global_bbox, "ruler_bbox": graph.ruler_bbox,
        "trace_pixels": int(mask.sum()), "grid_pixels": int(graph.grid_mask.sum()),
        "axis_pixels": int(graph.axis_mask.sum()),
        "annotation_pixels": int(graph.annotation_mask.sum()),
        "warnings": graph.warnings, "preprocessing_ambiguous_pixels": int(graph.ambiguous_mask.sum()),
        "filtering": {
            "gaussian_size": GAUSSIAN_SIZE, "sigma_pixels": GAUSSIAN_SIGMA,
            "lost_at_0_5": lost, "added_at_0_5": added,
            "sobel_max_magnitude": float(sobel.magnitude.max()),
        },
        "baseline_plot_y": baseline, "baseline_global_y": roi.bbox[1] + y0 + baseline,
        "observed_columns": int(trace.observed.sum()),
        "interpolated_columns": np.flatnonzero(trace.interpolated).tolist(),
        "ambiguous_columns": np.flatnonzero(trace.ambiguous).tolist(),
        "distance_to_mask_max_px": float(max(distances)),
        "distance_to_mask_mean_px": float(np.mean(distances)),
        "axis": asdict(calibration), "ocr_markers": markers, "ocr_text_rows": axis.text_rows,
        "accepted_labels": len(residuals), "seconds_per_pixel": calibration.seconds_per_pixel,
        "max_abs_residual_seconds": float(np.max(np.abs(residuals))),
        "rmse_residual_seconds": float(np.sqrt(np.mean(np.square(residuals)))),
        "boundary_hold_indices": np.flatnonzero(sampled.boundary_held).tolist(),
    }
    return sampled, result


def _save_audio(audio_dir: Path, evidence: Path, panels: list) -> float:
    """Quantiza a partir das séries em memória e verifica o PCM releído."""
    gain = compute_shared_gain(*(sampled.values for sampled, _ in panels))
    audio_dir.mkdir()
    for sampled, result in panels:
        name = result["signal"]
        path = audio_dir / f"{name}.wav"
        codes, saturated = quantize_pcm16(sampled.values, gain)
        export_wav(path, codes)
        decoded, header = validate_wav(path, codes)
        restored = decoded.astype(np.float64) / gain
        np.savez_compressed(
            evidence / name / "pcm.npz", quantized_pcm16=codes, decoded_pcm16=decoded,
            decoded_px=restored, quantization_error_px=restored - sampled.values,
        )
        result.update(
            wav_sha256=sha256(path.read_bytes()).hexdigest(), header=header,
            saturated_samples=saturated, metrics_px=compute_quantization_metrics(sampled.values, restored),
        )
    if len({result["wav_sha256"] for _, result in panels}) != len(SIGNAL_NAMES):
        raise ValueError("Os três painéis produziram WAVs com conteúdo repetido.")
    return gain


def run_pipeline(
    input_path: Path, output_root: Path, *, font_path: str | None = None,
    progress: Callable[[str], None] | None = None,
) -> dict:
    """Reconstrói três WAVs desde um PNG, sem ler intermediários anteriores."""
    start = perf_counter()
    timings: dict[str, float] = {}
    with _stage("Leitura e validação da imagem", timings, progress):
        input_path = Path(input_path).resolve()
        output_root = Path(output_root).resolve()
        managed_paths = [(output_root / "audio" / f"{name}.wav").resolve() for name in SIGNAL_NAMES]
        if input_path in managed_paths or input_path.is_relative_to((output_root / EVIDENCE_DIR).resolve()):
            raise ValueError("A imagem de entrada não pode ocupar um caminho gerado pelo pipeline.")
        raw = input_path.read_bytes()
        with Image.open(BytesIO(raw)) as source:
            if source.format != "PNG" or getattr(source, "n_frames", 1) != 1:
                raise ValueError("Forneça uma imagem PNG estática.")
            source.verify()
        with Image.open(BytesIO(raw)) as source:
            rgb = np.asarray(source.convert("RGB"))
    with _stage("Segmentação automática", timings, progress):
        rois = segment_graphs(rgb)
    with _stage("Preparação das saídas temporárias", timings, progress):
        output_root.mkdir(parents=True, exist_ok=True)
        staging = Path(mkdtemp(prefix=".reconstruction-", dir=output_root))

    keep_staging = False
    try:
        evidence = staging / EVIDENCE_DIR
        with _stage("Registro da figura e das ROIs", timings, progress):
            evidence.mkdir(parents=True)
            _save_roi_overview(evidence, raw, rois)
        panels = [_process_panel(roi, evidence, font_path, timings, progress) for roi in rois]
        with _stage("Ganho, quantização, exportação e verificação WAV", timings, progress):
            gain = _save_audio(staging / "audio", evidence, panels)
        metadata = {
            "source_sha256": sha256(raw).hexdigest(), "gain_codes_per_pixel": gain,
            "quantization_step_pixels": 1 / gain, "edge_hold_limit_pixels": EDGE_HOLD_PIXELS,
            "results": [result for _, result in panels], "stage_seconds": timings,
        }
        with _stage("Figuras de processamento e calibração", timings, progress):
            save_processing_figures(evidence, metadata["results"])
            save_calibration_figure(evidence, metadata["results"])
        metadata["elapsed_seconds"] = perf_counter() - start
        with _stage("Publicação dos resultados verificados", timings, progress):
            (evidence / "metadata.json").write_text(
                json.dumps(metadata, ensure_ascii=False, allow_nan=False, indent=2),
                encoding="utf-8",
            )
            _publish(staging, output_root)
        metadata["elapsed_seconds"] = perf_counter() - start
        return metadata
    except PipelineError as error:
        keep_staging = isinstance(error.__cause__, _PublicationError)
        raise
    finally:
        if not keep_staging:
            rmtree(staging)
