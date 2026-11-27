"""Converte as séries cardíacas calibradas em áudio PCM de 16 bits."""

import numpy as np
from numpy.typing import NDArray


SAMPLE_RATE = 5_000
SAMPLE_COUNT = 2_500
DURATION = SAMPLE_COUNT / SAMPLE_RATE
SIGNAL_NAMES = ("normal", "still", "vsd")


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


def validate_audio_signal(
    values: NDArray, sample_rate: int, duration: float
) -> NDArray[np.float64]:
    """Confere o contrato da série calibrada, sem alterar as amostras."""
    if not isinstance(sample_rate, (int, np.integer)) or sample_rate != SAMPLE_RATE:
        raise ValueError("A taxa deve ser um inteiro igual a 5.000 Hz.")
    if duration != DURATION:
        raise ValueError("A duração calibrada deve ser de 0,500 s.")
    samples = np.asarray(values)
    if samples.dtype != np.float64:
        raise TypeError("A série calibrada deve estar em float64.")
    samples = _real_vector(samples)
    if samples.size != SAMPLE_COUNT:
        raise ValueError("A série calibrada deve conter 2.500 amostras.")
    return samples
