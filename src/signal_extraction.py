"""Extrai traçados rasterizados e prepara amostras temporais em ponto flutuante.

As coordenadas de imagem têm origem no canto superior esquerdo. O módulo não
atribui unidades físicas à amplitude e não substitui uma calibração temporal
que não tenha sido lida com confiança a partir da régua.
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]


@dataclass(frozen=True)
class TimeCalibration:
    """Relação afim entre duas marcas globais da plotagem e tempo em segundos."""

    x0: float
    t0: float
    x1: float
    t1: float

    def __post_init__(self) -> None:
        """Rejeita escalas degeneradas ou que não avançam no tempo."""
        values = (self.x0, self.t0, self.x1, self.t1)
        if not all(np.isfinite(values)) or self.x1 <= self.x0 or self.t1 <= self.t0:
            raise ValueError("As marcas temporais devem ser finitas e crescentes.")

    @property
    def seconds_per_pixel(self) -> float:
        """Retorna a escala temporal determinada pelas duas marcas."""
        return (self.t1 - self.t0) / (self.x1 - self.x0)

    @property
    def duration(self) -> float:
        """Retorna a duração entre as marcas calibradas."""
        return self.t1 - self.t0

    def time_at(self, x: NDArray | float) -> FloatArray | float:
        """Converte x global em tempo usando interpolação afim."""
        result = self.t0 + (np.asarray(x) - self.x0) * self.seconds_per_pixel
        return float(result) if result.ndim == 0 else result.astype(np.float64)


@dataclass(frozen=True)
class ExtractedWaveform:
    """Trajetória por coluna, com candidatos, lacunas e incerteza observável."""

    x_local: NDArray[np.int64]
    y_local: FloatArray
    y_global: FloatArray
    amplitude_pixels: FloatArray
    observed: BoolArray
    interpolated: BoolArray
    ambiguous: BoolArray
    candidate_count: NDArray[np.int64]
    candidate_min_y: FloatArray
    candidate_max_y: FloatArray


@dataclass(frozen=True)
class ResampledWaveform:
    """Instantes relativos do raster e malha uniforme com estimativas de borda."""

    pixel_times: FloatArray
    times: FloatArray
    values: FloatArray
    boundary_held: BoolArray


def map_pixels_to_amplitude(y: NDArray, baseline_y: float, scale: float = 1.0) -> FloatArray:
    """Inverte o eixo vertical; amplitude relativa é scale × (baseline_y − y)."""
    values = np.asarray(y, dtype=np.float64)
    if values.ndim != 1 or np.isinf(values).any():
        raise ValueError("y deve ser um vetor sem infinitos; NaN representa ausência.")
    if not np.isfinite(baseline_y) or not np.isfinite(scale) or scale <= 0:
        raise ValueError("A linha de base e a escala devem ser finitas; escala positiva.")
    return scale * (baseline_y - values)


def _column_candidates(mask: BoolArray) -> tuple[list[list[float]], NDArray[np.int64]]:
    """Resume bandas verticais contíguas sem colapsar bandas separadas."""
    height, width = mask.shape
    candidates: list[list[float]] = []
    counts = np.zeros(width, dtype=np.int64)
    for x in range(width):
        rows = np.flatnonzero(mask[:, x])
        if not rows.size:
            candidates.append([])
            continue
        breaks = np.flatnonzero(np.diff(rows) > 1) + 1
        bands = np.split(rows, breaks)
        centers = [float(np.median(band)) for band in bands]
        candidates.append(centers)
        counts[x] = len(centers)
    return candidates, counts


def _track_candidates(candidates: list[list[float]], max_step: float) -> FloatArray:
    """Escolhe um caminho de mínimo custo, penalizando saltos entre colunas."""
    n = len(candidates)
    path = np.full(n, np.nan, dtype=np.float64)
    i = 0
    while i < n:
        if not candidates[i]:
            i += 1
            continue
        j = i
        while j < n and candidates[j]:
            j += 1
        layers = candidates[i:j]
        # Todas as bandas iniciais têm custo zero; argmin resolve empates
        # pela primeira banda na ordem vertical da imagem.
        costs = np.zeros(len(layers[0]), dtype=np.float64)
        back: list[NDArray[np.int64]] = []
        for previous, current in zip(layers, layers[1:]):
            transitions = np.array([[cost + min(abs(a - b), max_step) ** 2
                                     for cost, a in zip(costs, previous)]
                                    for b in current], dtype=np.float64)
            parent = transitions.argmin(axis=1)
            costs = transitions[np.arange(len(current)), parent]
            back.append(parent)
        selected = int(np.argmin(costs))
        indices = [selected]
        for parent in reversed(back):
            selected = int(parent[selected])
            indices.append(selected)
        indices.reverse()
        for offset, (layer, index) in enumerate(zip(layers, indices)):
            path[i + offset] = layer[index]
        i = j
    return path


def interpolate_missing_samples(
    values: NDArray, max_gap: int = 2
) -> tuple[FloatArray, BoolArray]:
    """Interpola lacunas internas curtas; extremidades e lacunas longas ficam NaN.

    Retorna uma cópia float64 e uma máscara que marca somente pontos estimados.
    """
    result = np.asarray(values, dtype=np.float64).copy()
    if result.ndim != 1 or max_gap < 0:
        raise ValueError("values deve ser 1D e max_gap não negativo.")
    if np.isinf(result).any():
        raise ValueError("values não pode conter infinitos.")
    missing = np.isnan(result)
    estimated = np.zeros(result.size, dtype=np.bool_)
    changes = np.diff(np.r_[False, missing, False].astype(np.int8))
    starts, ends = np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)
    for start, end in zip(starts, ends, strict=True):
        length = end - start
        if start == 0 or end == len(result) or length > max_gap:
            continue
        left, right = result[start - 1], result[end]
        if np.isfinite(left) and np.isfinite(right):
            result[start:end] = np.linspace(left, right, length + 2)[1:-1]
            estimated[start:end] = True
    return result, estimated


def extract_waveform(
    mask: NDArray, baseline_y: float, *, global_y0: int = 0,
    scale: float = 1.0, max_gap: int = 2, max_step: float | None = None,
) -> ExtractedWaveform:
    """Rastreia bandas candidatas com continuidade e preserva colunas ambíguas.

    A linha central de cada faixa é uma representação de pixels, não uma
    amplitude acústica. `baseline_y` é local à máscara; `global_y0` desloca y.
    """
    array = np.asarray(mask)
    if array.ndim != 2 or min(array.shape, default=0) < 1:
        raise ValueError("mask deve ser uma matriz 2D não vazia.")
    if array.dtype != np.bool_:
        raise TypeError("mask deve ser booleana para evitar limiares implícitos.")
    if not isinstance(global_y0, (int, np.integer)):
        raise TypeError("global_y0 deve ser inteiro.")
    candidates, count = _column_candidates(array)
    step = float(max_step if max_step is not None else max(2, array.shape[0] * 0.08))
    if not np.isfinite(step) or step <= 0:
        raise ValueError("max_step deve ser positivo e finito.")
    y = _track_candidates(candidates, step)
    observed = np.isfinite(y)
    y, interpolated = interpolate_missing_samples(y, max_gap)
    ambiguous = count > 1
    minima = np.array([min(c) if c else np.nan for c in candidates], dtype=np.float64)
    maxima = np.array([max(c) if c else np.nan for c in candidates], dtype=np.float64)
    x = np.arange(array.shape[1], dtype=np.int64)
    return ExtractedWaveform(
        x_local=x, y_local=y, y_global=y + global_y0,
        amplitude_pixels=map_pixels_to_amplitude(y, baseline_y, scale),
        observed=observed, interpolated=interpolated, ambiguous=ambiguous,
        candidate_count=count, candidate_min_y=minima, candidate_max_y=maxima,
    )


def resample_signal(
    times: NDArray, values: NDArray, duration: float, sample_rate: int = 5000
) -> tuple[FloatArray, FloatArray]:
    """Interpola linearmente em [0,duration), sem extrapolar além dos dados.

    N = round(T fs); duração do vetor é N/fs, enquanto a distância entre as
    amostras extremas é (N−1)/fs. Lacunas não finitas devem ser tratadas antes.
    """
    t = np.asarray(times, dtype=np.float64)
    v = np.asarray(values, dtype=np.float64)
    if t.ndim != 1 or v.ndim != 1 or t.size != v.size or t.size < 2:
        raise ValueError("times e values devem ser vetores alinhados com ao menos 2 pontos.")
    if not np.isfinite(t).all() or not np.isfinite(v).all() or np.any(np.diff(t) <= 0):
        raise ValueError("Entradas devem ser finitas e times estritamente crescentes.")
    if not np.isfinite(duration) or duration <= 0 or not isinstance(sample_rate, int) or sample_rate <= 0:
        raise ValueError("duration e sample_rate devem ser positivos.")
    count = int(round(duration * sample_rate))
    if count == 0:
        raise ValueError("A duração não comporta uma amostra na taxa solicitada.")
    target = np.arange(count, dtype=np.float64) / sample_rate
    if t[0] > target[0] or t[-1] < target[-1]:
        raise ValueError("A série observada não cobre a malha [0, duration).")
    return target, np.interp(target, t, v).astype(np.float64)


def resample_calibrated_waveform(
    x_pixels: NDArray,
    amplitude: NDArray,
    calibration: TimeCalibration,
    *,
    sample_rate: int = 5000,
    edge_hold_pixels: float = 0.0,
) -> ResampledWaveform:
    """Mapeia a trajetória em segundos e registra toda estimativa nas bordas.

    Os NaN externos não são usados como observações. Se autorizado pelo
    chamador, a última amplitude disponível pode cobrir um trecho curto
    na borda, por extensão constante e com indicador em cada amostra.
    """
    x = np.asarray(x_pixels, dtype=np.float64)
    values = np.asarray(amplitude, dtype=np.float64)
    if x.ndim != 1 or values.shape != x.shape:
        raise ValueError("As coordenadas e amplitudes devem ser vetores alinhados.")
    if not np.isfinite(x).all() or np.any(np.diff(x) <= 0) or np.isinf(values).any():
        raise ValueError("As coordenadas devem crescer e as amplitudes não podem conter infinitos.")
    if not isinstance(sample_rate, int) or sample_rate <= 0:
        raise ValueError("A taxa de amostragem deve ser um inteiro positivo.")
    if not np.isfinite(edge_hold_pixels) or edge_hold_pixels < 0:
        raise ValueError("O limite de extensão na borda deve ser finito e não negativo.")

    available = np.flatnonzero(np.isfinite(values))
    if available.size < 2:
        raise ValueError("A trajetória precisa de pelo menos duas amplitudes disponíveis.")
    first, last = available[[0, -1]]
    if available.size != last - first + 1:
        raise ValueError("A trajetória contém lacuna interna não resolvida.")

    scale = calibration.seconds_per_pixel
    pixel_times = (x - calibration.x0) * scale
    support_times = pixel_times[first:last + 1]
    support_values = values[first:last + 1]
    first_time, last_time = support_times[[0, -1]]
    target_last = (round(calibration.duration * sample_rate) - 1) / sample_rate
    if max(first_time, target_last - last_time) > edge_hold_pixels * scale:
        raise ValueError("A margem sem amplitude excede o limite de extensão na borda.")
    if first_time > 0:
        support_times = np.r_[0.0, support_times]
        support_values = np.r_[support_values[0], support_values]
    if last_time < target_last:
        support_times = np.r_[support_times, target_last]
        support_values = np.r_[support_values, support_values[-1]]

    times, sampled = resample_signal(support_times, support_values, calibration.duration, sample_rate)
    held = (times < first_time) | (times > last_time)
    return ResampledWaveform(pixel_times, times, sampled, held)
