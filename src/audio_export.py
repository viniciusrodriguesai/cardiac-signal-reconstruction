"""Converte as séries cardíacas calibradas em áudio PCM de 16 bits."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile
from time import perf_counter
import wave

import numpy as np
from numpy.typing import NDArray


SAMPLE_RATE = 5_000
SAMPLE_COUNT = 2_500
DURATION = SAMPLE_COUNT / SAMPLE_RATE
# 1 ps absorve arredondamento float64 e é 200 milhões de vezes menor que 1 frame.
TIME_TOLERANCE_SECONDS = 1e-12
SIGNAL_NAMES = ("normal", "still", "vsd")
PCM_MIN = -32_768
PCM_MAX = 32_767
PEAK_FRACTION = 0.95
CHANNELS = 1
SAMPLE_WIDTH = 2


@dataclass(frozen=True)
class CalibratedAudio:
    """Reúne amostras, instantes e proveniência local para a exportação."""

    values: NDArray[np.float64]
    times: NDArray[np.float64]
    absolute_times: NDArray[np.float64]
    boundary_held: NDArray[np.bool_]
    source_sha256: str


def _real_vector(values: NDArray) -> NDArray[np.float64]:
    """Valida um vetor real finito e disponibiliza seus valores em float64."""
    array = np.asarray(values)
    if array.ndim != 1 or not array.size:
        raise ValueError("As amplitudes devem formar um vetor 1D não vazio.")
    if array.dtype.kind not in "iuf":
        raise TypeError("As amplitudes devem ser numéricas e reais.")
    with np.errstate(over="ignore"):
        samples = array.astype(np.float64, copy=False)
    if not np.isfinite(samples).all():
        raise ValueError("As amplitudes devem ser finitas em float64.")
    return samples


def compute_shared_gain(*signals: NDArray) -> float:
    """Leva o maior módulo do conjunto a 95% do limite positivo do PCM."""
    if not signals:
        raise ValueError("Forneça pelo menos uma série para calcular o ganho.")
    peak = max(float(np.abs(_real_vector(signal)).max()) for signal in signals)
    if peak == 0:
        return 1.0
    gain = PEAK_FRACTION * PCM_MAX / peak
    if not np.isfinite(gain):
        raise ValueError("O pico é pequeno demais para um ganho finito em float64.")
    return gain


def validate_audio_signal(
    values: NDArray, sample_rate: int, duration: float
) -> NDArray[np.float64]:
    """Confere o contrato da série calibrada, sem alterar as amostras."""
    if not isinstance(sample_rate, (int, np.integer)) or sample_rate != SAMPLE_RATE:
        raise ValueError("A taxa deve ser um inteiro igual a 5.000 Hz.")
    if not np.isclose(duration, DURATION, rtol=0, atol=TIME_TOLERANCE_SECONDS):
        raise ValueError("A duração calibrada deve ser de 0,500 s.")
    samples = np.asarray(values)
    if samples.dtype != np.float64:
        raise TypeError("A série calibrada deve estar em float64.")
    samples = _real_vector(samples)
    if samples.size != SAMPLE_COUNT:
        raise ValueError("A série calibrada deve conter 2.500 amostras.")
    return samples


def load_calibrated_audio(path: Path, calibration: dict) -> CalibratedAudio:
    """Lê o NPZ da Etapa 7 e confere sua identidade e malha com os metadados."""
    if path.parent.name != calibration["signal"] or path.parent.name not in SIGNAL_NAMES:
        raise ValueError("O painel do NPZ difere da identificação da calibração.")
    raw = path.read_bytes()
    with np.load(BytesIO(raw), allow_pickle=False) as data:
        rate = data["sample_rate_hz"].item()
        duration = data["duration_seconds"].item()
        samples = validate_audio_signal(data["amplitude_pixels"], rate, duration)
        times = data["time_relative_seconds"]
        absolute_times = data["time_absolute_seconds"]
        held = data["boundary_held"]

    expected_times = np.arange(SAMPLE_COUNT, dtype=np.float64) / SAMPLE_RATE
    axis = calibration["axis"]
    start, end = axis["t0"], axis["t1"]
    if (
        any(array.shape != samples.shape or array.dtype != np.float64
            for array in (times, absolute_times))
        or not np.allclose(times, expected_times, rtol=0, atol=TIME_TOLERANCE_SECONDS)
        or not np.allclose(absolute_times, start + expected_times, rtol=0,
                           atol=TIME_TOLERANCE_SECONDS)
        or not np.isclose(end - start, duration, rtol=0, atol=TIME_TOLERANCE_SECONDS)
        or calibration["sample_rate_hz"] != rate
        or not np.isclose(calibration["duration_seconds"], duration, rtol=0,
                          atol=TIME_TOLERANCE_SECONDS)
        or calibration["sample_count"] != samples.size
        or not np.isclose(calibration["last_sample_seconds_relative"], times[-1],
                          rtol=0, atol=TIME_TOLERANCE_SECONDS)
        or held.shape != samples.shape or held.dtype != np.bool_
        or np.flatnonzero(held).tolist() != calibration["boundary_hold_sample_indices"]
    ):
        raise ValueError(f"{path.parent.name}: a malha temporal difere da calibração.")
    return CalibratedAudio(samples, times, absolute_times, held, sha256(raw).hexdigest())


def _validate_gain(gain: float) -> None:
    """Exige um ganho real, positivo e finito."""
    if not np.isfinite(gain) or gain <= 0:
        raise ValueError("O ganho deve ser positivo e finito.")


def quantize_pcm16(values: NDArray, gain: float) -> tuple[NDArray[np.int16], int]:
    """Arredonda para o inteiro mais próximo, com empates para o par.

    Retorna os códigos PCM e a quantidade de amostras alteradas pelo clipping.
    """
    samples = _real_vector(values)
    _validate_gain(gain)
    if gain > 1:
        # Acima de ±65536 códigos, o resultado já estaria saturado.
        # Limitar o operando evita overflow float64 sem mudar essa contagem.
        safe_limit = 65_536 / gain
        samples = np.clip(samples, -safe_limit, safe_limit)
    rounded = np.rint(samples * gain)
    clipped = np.clip(rounded, PCM_MIN, PCM_MAX)
    return clipped.astype(np.int16), int(np.count_nonzero(rounded != clipped))


def _pcm_vector(codes: NDArray) -> NDArray[np.int16]:
    """Confere a forma da entrega e converte apenas a ordem nativa dos bytes."""
    pcm = np.asarray(codes)
    if pcm.shape != (SAMPLE_COUNT,) or pcm.dtype.kind != "i" or pcm.dtype.itemsize != 2:
        raise ValueError("São necessários 2.500 códigos inteiros assinados de 16 bits.")
    return pcm.astype(np.int16, copy=False)


def export_wav(path: Path, codes: NDArray) -> None:
    """Grava PCM mono a 5.000 Hz e publica o arquivo depois de fechar a escrita."""
    pcm = _pcm_vector(codes)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            with wave.open(stream, "wb") as writer:
                writer.setnchannels(CHANNELS)
                writer.setsampwidth(SAMPLE_WIDTH)
                writer.setframerate(SAMPLE_RATE)
                # wave recebe bytes nativos e grava PCM little-endian.
                writer.writeframes(pcm.tobytes())
            stream.close()
            temporary.replace(path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


def validate_wav(path: Path, expected: NDArray) -> tuple[NDArray[np.int16], dict]:
    """Reabre o WAV da entrega, validando cabeçalho, bytes e cada amostra."""
    pcm = _pcm_vector(expected)
    block_size = CHANNELS * SAMPLE_WIDTH
    data_size = SAMPLE_COUNT * block_size
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + data_size, b"WAVE", b"fmt ", 16,
        1, CHANNELS, SAMPLE_RATE, SAMPLE_RATE * block_size, block_size,
        8 * SAMPLE_WIDTH, b"data", data_size,
    )
    with path.open("rb") as stream:
        if stream.read(len(header)) != header or stream.seek(0, 2) != len(header) + data_size:
            raise ValueError(f"{path.name}: cabeçalho ou tamanho WAV incompatível.")
        stream.seek(0)
        with wave.open(stream, "rb") as reader:
            channels, width, rate, count, compression, _ = reader.getparams()
            payload = reader.readframes(count)
    decoded = np.frombuffer(payload, dtype=np.int16).copy()
    if not np.array_equal(decoded, pcm):
        raise ValueError(f"{path.name}: amostras lidas diferem dos códigos quantizados.")
    return decoded, {
        "format": "RIFF/WAVE", "encoding": "PCM", "format_tag": 1, "compression": compression,
        "byte_order": "little-endian", "channels": channels, "bytes_per_sample": width,
        "bits_per_sample": 8 * width, "sample_rate_hz": rate, "frame_count": count,
        "duration_seconds": count / rate, "byte_rate": rate * channels * width,
        "header_bytes": len(header), "data_bytes": len(payload), "file_bytes": len(header) + len(payload),
        "exact_pcm_match": True,
    }


def _amplitude_statistics(samples: NDArray[np.float64]) -> dict[str, float]:
    """Resume a amplitude na unidade relativa, incluindo desvio populacional."""
    return {
        "min": float(samples.min()), "max": float(samples.max()),
        "mean": float(samples.mean()), "std": float(samples.std()),
        "rms": float(np.sqrt(np.mean(samples**2))),
    }


def compute_quantization_metrics(values: NDArray, restored: NDArray) -> dict:
    """Compara a série de entrada e a releitura, na mesma escala relativa."""
    original = _real_vector(values)
    decoded = _real_vector(restored)
    if decoded.shape != original.shape:
        raise ValueError("As séries comparadas devem ter o mesmo comprimento.")
    error = decoded - original
    mse = float(np.mean(error**2))
    rmse = float(np.sqrt(mse))
    before = _amplitude_statistics(original)
    after = _amplitude_statistics(decoded)
    # O JSON usa null quando o quociente em decibéis não é finito.
    sqnr = 20 * np.log10(before["rms"] / rmse) if before["rms"] and rmse else None
    return {
        "before": before, "after": after, "mae": float(np.mean(np.abs(error))),
        "mse": mse, "rmse": rmse, "max_abs_error": float(np.max(np.abs(error))),
        "sqnr_db": float(sqnr) if sqnr is not None else None,
    }


def _save_comparison(path: Path) -> None:
    """Plota as ondas alinhadas, o erro e a distribuição dos três painéis."""
    from matplotlib.figure import Figure

    figure = Figure(figsize=(14, 8), layout="constrained")
    axes = figure.subplots(3, 3, sharex="col", sharey="col",
                           width_ratios=(3, 2, 1.6))
    for name, (waveform, residual, histogram) in zip(SIGNAL_NAMES, axes, strict=True):
        with np.load(path.parent / name / "samples.npz", allow_pickle=False) as data:
            time_ms = 1000 * data["time_relative_seconds"]
            original, restored = data["before_pcm_px"], data["decoded_px"]
            error = data["quantization_error_px"]
        waveform.plot(time_ms, original, label="Etapa 7", color="#1b4973", linewidth=1.5)
        waveform.plot(time_ms, restored, "--", label="WAV relido", color="#c25732", linewidth=0.85)
        waveform.set_ylabel(f"{name.capitalize()}\nAmplitude (px)")
        residual.plot(time_ms, 1000 * error, color="#1b4973", linewidth=0.7)
        histogram.hist([original, restored], bins=np.linspace(-65, 65, 53), histtype="step",
                       color=["#1b4973", "#c25732"], log=True)
        for axis in (waveform, residual, histogram):
            axis.grid(alpha=0.2)
    for axis, title in zip(axes[0], ("Formas de onda", "Erro WAV − Etapa 7", "Distribuição"),
                           strict=True):
        axis.set_title(title)
    axes[0, 0].legend(loc="upper right")
    for axis in axes[:, 1]:
        axis.set_ylabel("Erro (milésimos de px)")
    for axis in axes[:, 2]:
        axis.set_ylabel("Amostras")
    for axis in axes[-1, :2]:
        axis.set_xlabel("Tempo relativo (ms)")
    axes[-1, 2].set_xlabel("Amplitude (px)")
    figure.savefig(path, dpi=150)


def reconstruct_audio(output_root: Path) -> dict:
    """Exporta o conjunto calibrado e registra as evidências locais da conversão."""
    started = perf_counter()
    calibration_path = output_root / "intermediate/time_calibration/time_calibration_metadata.json"
    calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
    panels = {item["signal"]: item for item in calibration["results"]}
    if len(calibration["results"]) != len(SIGNAL_NAMES) or panels.keys() != set(SIGNAL_NAMES):
        raise ValueError("A calibração precisa identificar Normal, Still e VSD uma vez cada.")
    series = {
        name: load_calibrated_audio(output_root / "waveforms" / name / "resampled_5000hz.npz",
                                    panels[name])
        for name in SIGNAL_NAMES
    }
    gain = compute_shared_gain(*(item.values for item in series.values()))
    audio_dir = output_root / "audio"
    evidence_dir = output_root / "intermediate/audio_export"
    audio_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for name, item in series.items():
        panel_start = perf_counter()
        combined_path = audio_dir / f"{name}.wav"
        codes, saturated = quantize_pcm16(item.values, gain)
        export_wav(combined_path, codes)
        decoded, header = validate_wav(combined_path, codes)
        restored = decoded.astype(np.float64) / gain
        metrics = compute_quantization_metrics(item.values, restored)
        directory = evidence_dir / name
        directory.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            directory / "samples.npz", time_relative_seconds=item.times,
            time_absolute_seconds=item.absolute_times, boundary_held=item.boundary_held,
            before_pcm_px=item.values, quantized_pcm16=codes, decoded_pcm16=decoded,
            decoded_px=restored, quantization_error_px=restored - item.values,
        )
        results.append({
            "signal": name, "input_npz_sha256": item.source_sha256,
            "input_dtype": str(item.values.dtype), "input_shape": list(item.values.shape),
            "input_nan_count": int(np.count_nonzero(np.isnan(item.values))),
            "input_infinite_count": int(np.count_nonzero(np.isinf(item.values))),
            "calibrated_start_seconds": panels[name]["axis"]["t0"],
            "calibrated_end_seconds": panels[name]["axis"]["t1"],
            "sample_interval_seconds": 1 / SAMPLE_RATE, "last_sample_seconds_relative": float(item.times[-1]),
            "boundary_hold_sample_indices": np.flatnonzero(item.boundary_held).tolist(),
            "metrics_px": metrics, "saturated_samples": saturated,
            "pcm_min": int(decoded.min()), "pcm_max": int(decoded.max()),
            "wav_sha256": sha256(combined_path.read_bytes()).hexdigest(), "header": header,
            "elapsed_seconds": perf_counter() - panel_start,
        })
    if len({item["wav_sha256"] for item in results}) != len(SIGNAL_NAMES):
        raise ValueError("Os três WAVs oficiais devem conter dados distintos.")
    plot_started = perf_counter()
    _save_comparison(evidence_dir / "waveform_comparison.png")
    metadata = {
        "source_figure_sha256": calibration["source_sha256"],
        "gain_codes_per_pixel": gain, "peak_fraction_of_positive_full_scale": PEAK_FRACTION,
        "quantization_step_pixels": 1 / gain,
        "global_input_peak_pixels": max(float(np.abs(item.values).max()) for item in series.values()),
        "results": results, "distinct_wav_files": True,
        "plot_elapsed_seconds": perf_counter() - plot_started,
        "elapsed_seconds": perf_counter() - started,
    }
    path = evidence_dir / "audio_export_metadata.json"
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    return metadata
