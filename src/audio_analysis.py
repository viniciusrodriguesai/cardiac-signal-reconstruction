"""Mede os WAVs relidos e compara seus perfis temporais e espectrais."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

from matplotlib.figure import Figure
import numpy as np

from src.audio_export import PCM_MAX, PCM_MIN, SAMPLE_RATE, compute_quantization_metrics, validate_wav
from src.pipeline import EVIDENCE_DIR


ENERGY_WINDOW_MS = 50
SPECTRAL_THRESHOLD_HZ = 250


def _compare_signal(codes: np.ndarray, before: np.ndarray, gain: float) -> tuple[dict, np.ndarray, np.ndarray]:
    samples = codes.astype(np.float64)
    energy = np.square(samples)
    window_size = SAMPLE_RATE * ENERGY_WINDOW_MS // 1000
    energy_by_window = energy.reshape(-1, window_size).sum(axis=1)
    total_energy = float(energy_by_window.sum())

    # Remoção da média antes da Hann. Dobram-se bins com par em frequência negativa.
    frequencies = np.fft.rfftfreq(samples.size, d=1 / SAMPLE_RATE)
    power = np.square(np.abs(np.fft.rfft((samples - samples.mean()) * np.hanning(samples.size))))
    power[1:-1] *= 2  # Amostra de Nyquist presente para os 2.500 frames (N par).
    total_power = float(power.sum())
    fraction = power / total_power if total_power else power
    metrics = {
        "pcm_min": int(codes.min()), "pcm_max": int(codes.max()),
        "pcm_mean": float(samples.mean()), "pcm_std": float(samples.std()),
        "pcm_rms": float(np.sqrt(energy.mean())), "pcm_abs_peak": int(np.abs(samples).max()),
        "pcm_energy_sum_codes_squared": total_energy,
        "pcm_limit_samples": int(np.count_nonzero((codes == PCM_MIN) | (codes == PCM_MAX))),
        "energy_50ms_codes_squared": energy_by_window.tolist(),
        "energy_50ms_fraction": (energy_by_window / total_energy if total_energy else energy_by_window).tolist(),
        "spectral_centroid_hz": float(frequencies @ fraction) if total_power else None,
        "spectral_fraction_above_250hz": float(fraction[frequencies > SPECTRAL_THRESHOLD_HZ].sum()),
        "quantization_px": compute_quantization_metrics(before, samples / gain),
    }
    return metrics, frequencies, fraction


def analyze_audio(output_root: Path) -> dict:
    """Verifica a correspondência com os intermediários e reúne métricas em disco."""
    evidence = output_root / EVIDENCE_DIR
    metadata = json.loads((evidence / "metadata.json").read_text(encoding="utf-8"))
    gain = metadata["gain_codes_per_pixel"]
    results = []
    figure = Figure(figsize=(11, 8), layout="constrained")
    axes = figure.subplots(3, 2, sharex="col", sharey="col")
    for item, (temporal, spectral) in zip(metadata["results"], axes, strict=True):
        name = item["signal"]
        path = output_root / "audio" / f"{name}.wav"
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != item["wav_sha256"]:
            raise ValueError(f"O WAV de {name} difere do registrado pela reconstrução.")
        with np.load(evidence / name / "pcm.npz", allow_pickle=False) as pcm:
            codes, header = validate_wav(path, pcm["quantized_pcm16"])
        with np.load(evidence / name / "resampled_5000hz.npz", allow_pickle=False) as sampled:
            metrics, frequencies, power = _compare_signal(codes, sampled["amplitude_pixels"], gain)
        results.append({"signal": name, "wav_sha256": digest, "header": header, **metrics})

        starts = ENERGY_WINDOW_MS * np.arange(len(metrics["energy_50ms_fraction"]))
        temporal.bar(starts, 100 * np.array(metrics["energy_50ms_fraction"]), align="edge",
                     width=ENERGY_WINDOW_MS - 2, color="#30658c")
        temporal.set_ylabel(f"{name.upper()}\nEnergia (%)")
        spectral.plot(frequencies, 100 * power, color="#30658c", linewidth=0.95)
        spectral.axvline(SPECTRAL_THRESHOLD_HZ, color="#b94c30", linewidth=0.9, linestyle="--")
        spectral.set_ylabel("Energia por bin (%)")
        for axis in (temporal, spectral):
            axis.grid(alpha=0.18)
    axes[0, 0].set_title("Energia de cada intervalo de 50 ms")
    axes[0, 1].set_title("Energia espectral · Hann")
    axes[-1, 0].set_xlabel("Tempo relativo (ms)")
    axes[-1, 1].set_xlabel("Frequência (Hz)")
    axes[-1, 1].set_xlim(0, SAMPLE_RATE / 2)
    figure.savefig(evidence / "energy_comparison.png", dpi=220)

    summary = {
        "temporal_energy": "Soma de códigos PCM ao quadrado, janelas contíguas de 50 ms.",
        "spectral_energy": "Remove média, aplica Hann simétrica e RFFT sem zero padding. "
                           "Energia unilateral |X|², com dobro nos bins internos. "
                           "Frações normalizadas pela energia total da série janelada.",
        "spectral_bin_spacing_hz": SAMPLE_RATE / results[0]["header"]["frame_count"],
        "results": results,
    }
    (evidence / "audio_metrics.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8",
    )
    fields = ("signal", "pcm_min", "pcm_max", "pcm_mean", "pcm_std", "pcm_rms", "pcm_abs_peak",
              "pcm_energy_sum_codes_squared", "pcm_limit_samples", "spectral_centroid_hz",
              "spectral_fraction_above_250hz")
    with (evidence / "audio_metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    arguments = parser.parse_args()
    try:
        analyze_audio(arguments.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Falha na análise: {error}\n")
    print(arguments.output / EVIDENCE_DIR / "audio_metrics.json")
