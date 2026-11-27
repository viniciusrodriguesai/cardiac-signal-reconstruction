"""Associa rótulos decimais a marcas da grade e valida a escala temporal."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from itertools import combinations

import numpy as np

from src.decimal_recognition import DecimalReading, recognize_decimal, ruler_label_regions
from src.segmentation import Box
from src.signal_extraction import TimeCalibration


@dataclass(frozen=True)
class TimeMarker:
    """Marca global e evidência OCR correspondente, ordenada por erro visual."""

    x: float
    label_region: tuple[int, int] | None
    readings: tuple[DecimalReading, ...]


@dataclass(frozen=True)
class AxisCalibration:
    """Calibração aceita, escolhas de OCR e resíduos em segundos."""

    calibration: TimeCalibration
    markers: tuple[TimeMarker, ...]
    selected: tuple[DecimalReading | None, ...]
    residual_seconds: tuple[float | None, ...]
    text_rows: tuple[int, int]


def grid_marker_positions(grid_mask: np.ndarray, plot_bbox: Box) -> np.ndarray:
    """Projeta a grade preservada e estima as marcas extremas pelas internas."""
    if grid_mask.ndim != 2 or grid_mask.dtype != np.bool_:
        raise ValueError("A grade deve ser uma máscara booleana 2D.")
    left, top, right, bottom = plot_bbox
    if not (0 <= left < right <= grid_mask.shape[1] and 0 <= top < bottom <= grid_mask.shape[0]):
        raise ValueError("Caixa de plotagem fora da máscara de grade.")

    # A remoção gráfica classifica as molduras como eixos. A grade interna
    # localiza melhor os centros das duas marcas extremas que a espessura do quadro.
    support = grid_mask[top:bottom, left:right].mean(axis=0)
    columns = np.flatnonzero(support >= 0.48)
    interior_margin = max(4, (right - left) * 0.015)
    columns = columns[(columns >= interior_margin) & (columns < right - left - interior_margin)]
    if columns.size == 0:
        raise ValueError("Nenhuma marca vertical interna detectada na grade.")
    groups = np.split(columns, np.flatnonzero(np.diff(columns) > 3) + 1)
    centers = np.array([left + np.average(group, weights=support[group]) for group in groups])
    if len(centers) < 3:
        raise ValueError("A grade precisa de pelo menos três marcas verticais internas.")

    indices = np.arange(1, len(centers) + 1)
    step, origin = np.polyfit(indices, centers, 1)
    last = origin + step * (len(centers) + 1)
    end_tolerance = max(2.0, 0.05 * step)
    if (step < 8 or np.max(np.abs(centers - (origin + step * indices))) > 1.5
            or abs(origin - left) > end_tolerance or abs(last - (right - 1)) > end_tolerance):
        raise ValueError("Marcas da grade incompatíveis com um espaçamento regular e com a moldura.")
    return np.r_[origin, centers, last]


def associate_label_regions(
    marks: np.ndarray, regions: list[tuple[int, int]],
) -> list[tuple[int, int] | None]:
    """Associa caixas aos centros mais próximos dentro de uma margem em pixels."""
    marks = np.asarray(marks, dtype=np.float64)
    if marks.ndim != 1 or marks.size < 2 or not np.isfinite(marks).all() or np.any(np.diff(marks) <= 0):
        raise ValueError("As posições das marcas devem ser finitas e crescentes.")
    gaps = np.diff(marks)
    tolerance = 0.32 * np.minimum(np.r_[gaps[0], gaps], np.r_[gaps, gaps[-1]])
    result = [None] * len(marks)
    for left, right in regions:
        center = (left + right - 1) / 2
        index = int(np.argmin(np.abs(marks - center)))
        if abs(marks[index] - center) <= tolerance[index]:
            if result[index] is not None:
                raise ValueError("Mais de uma região de texto coincide com a mesma marca.")
            result[index] = (left, right)
    return result


def _numeric_candidates(marker: TimeMarker) -> dict[Fraction, DecimalReading]:
    """Consolida ponto/vírgula e limita a seleção a hipóteses visuais próximas."""
    candidates: dict[Fraction, DecimalReading] = {}
    if not marker.readings:
        return candidates
    best = marker.readings[0].error
    for reading in marker.readings:
        if reading.error <= min(0.34, best + 0.045):
            value = Fraction(Decimal(reading.text.replace(",", ".")))
            candidates.setdefault(value, reading)
    return candidates


def fit_time_axis(
    markers: tuple[TimeMarker, ...], text_rows: tuple[int, int],
) -> AxisCalibration:
    """Valida um intervalo crescente com OCR independente e múltiplas marcas.

    A grade é regular. Um modelo é derivado de pares das melhores leituras
    locais e testa as demais. Toda marca aceita, inclusive as duas extremas,
    precisa ter uma hipótese produzida pelo OCR para aquele valor.
    """
    positions = np.array([marker.x for marker in markers])
    count = len(markers)
    if count < 4 or not np.isfinite(positions).all() or np.any(np.diff(positions) <= 0):
        raise ValueError("A calibração precisa de ao menos quatro marcas crescentes.")
    candidates = [_numeric_candidates(marker) for marker in markers]
    if not candidates[0] or not candidates[-1]:
        raise ValueError("OCR sem leitura válida nas duas extremidades da régua.")
    primary = [(index, next(iter(options))) for index, options in enumerate(candidates) if options]
    models = set()
    for (i, first), (j, second) in combinations(primary, 2):
        if second > first:
            step = (second - first) / (j - i)
            models.add((first - i * step, step))

    accepted = []
    for origin, step in sorted(models):
        values = [origin + step * i for i in range(count)]
        matches = [options.get(value) for options, value in zip(candidates, values, strict=True)]
        if matches[0] is None or matches[-1] is None:
            continue
        support = sum(reading is not None for reading in matches)
        direct = sum(value == values[index] for index, value in primary)
        if support < max(4, int(np.ceil(0.8 * count))) or direct < max(3, int(np.ceil(0.6 * count))):
            continue
        loss = sum(reading.error - markers[i].readings[0].error
                   for i, reading in enumerate(matches) if reading is not None)
        accepted.append((support, direct, loss, values, matches))
    if not accepted:
        raise ValueError("As leituras OCR não sustentam uma escala temporal crescente e consistente.")
    accepted.sort(key=lambda model: (-model[0], -model[1], model[2]))
    support, direct, loss, values, matches = accepted[0]
    if len(accepted) > 1:
        other_support, other_direct, other_loss, _, _ = accepted[1]
        if (support, direct) == (other_support, other_direct) and other_loss - loss < 0.02:
            raise ValueError("Duas escalas temporais têm evidência visual semelhante.")

    calibration = TimeCalibration(positions[0], float(values[0]), positions[-1], float(values[-1]))
    residuals = tuple(
        float(value) - calibration.time_at(x) if reading else None
        for value, x, reading in zip(values, positions, matches, strict=True)
    )
    # Uma marca deslocada mais de 1,5 pixel denuncia associação ou grade ruim.
    if max(abs(r) for r in residuals if r is not None) > 1.5 * calibration.seconds_per_pixel:
        raise ValueError("O erro espacial das marcas supera o limite de calibração.")
    return AxisCalibration(calibration, markers, tuple(matches), residuals, text_rows)


def calibrate_time_ruler(
    ruler: np.ndarray,
    grid_mask: np.ndarray,
    plot_bbox: Box,
    *,
    global_x0: int = 0,
    font_path: str | None = None,
) -> AxisCalibration:
    """Calibra a régua RGB e a grade na mesma referência horizontal da ROI."""
    if ruler.ndim < 2 or grid_mask.ndim != 2 or ruler.shape[1] != grid_mask.shape[1]:
        raise ValueError("A régua RGB e a grade devem ter a mesma largura na ROI.")
    positions = grid_marker_positions(grid_mask, plot_bbox)
    ink, text_rows, regions = ruler_label_regions(ruler)
    associated = associate_label_regions(positions, regions)
    markers = tuple(
        TimeMarker(float(x + global_x0), region,
                   recognize_decimal(ink, text_rows, region, font_path=font_path) if region else ())
        for x, region in zip(positions, associated, strict=True)
    )
    return fit_time_axis(markers, text_rows)
