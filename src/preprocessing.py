"""Separa os traçados dos elementos gráficos nas ROIs RGB da Figure1."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from src.segmentation import Box


Mask = NDArray[np.bool_]
Image = NDArray[np.uint8]


@dataclass(frozen=True)
class PreprocessingParameters:
    """Limiares de cor, projeção e geometria para painéis no leiaute oficial."""

    blue_excess: int = 2
    structure_max_level: int = 245
    neutral_chroma: int = 8
    frame_support: float = 0.45
    line_support: float = 0.60
    minimum_visible_line: float = 0.12


def _runs(selected: Mask) -> list[tuple[int, int]]:
    """Agrupa posições consecutivas em intervalos com fim exclusivo."""
    edges = np.flatnonzero(np.diff(np.r_[False, selected, False])).tolist()
    return list(zip(edges[::2], edges[1::2], strict=True))


def _plot_box(structure: Mask, support: float) -> Box:
    """Encontra o quadro por projeções, mesmo sem uma borda superior horizontal."""
    horizontal = _runs(structure.mean(axis=1) >= support)
    if len(horizontal) < 2:
        raise ValueError("Estrutura horizontal insuficiente para delimitar a plotagem.")

    bottom, bottom_end = horizontal[-1]
    # A última faixa pode incluir toda a régua cinza. Estime a largura
    # da linha de fechamento pela espessura típica das outras linhas.
    row_thickness = max(1, int(np.median([b - a for a, b in horizontal[:-1]])))
    y1 = min(bottom + row_thickness, bottom_end)
    vertical = _runs(structure[:y1].mean(axis=0) >= support)
    if len(vertical) < 3:
        raise ValueError("Estrutura vertical insuficiente para delimitar a plotagem.")

    left, left_end = vertical[0]
    right, right_end = vertical[-1]
    inner_widths = [b - a for a, b in vertical[1:-1]]
    column_thickness = max(1, round(float(np.median(inner_widths))))
    # Uma faixa lateral larga pode unir a régua vertical à borda do quadro.
    # Nessa situação, conservar junto ao interior a espessura típica da linha.
    x0, x1 = left, right_end
    if left_end - left > 2 * column_thickness:
        x0 = left_end - column_thickness
    if right_end - right > 2 * column_thickness:
        x1 = right + column_thickness

    # As colunas internas revelam o topo mesmo quando falta a linha superior.
    top_rows = [
        int(np.flatnonzero(structure[:y1, (a + b - 1) // 2])[0])
        for a, b in vertical[1:-1]
    ]
    y0 = min(horizontal[0][0], int(np.median(top_rows)))
    if y0 >= bottom or x0 >= x1:
        raise ValueError("Limites incompatíveis da área de plotagem.")
    return x0, y0, x1, y1


def _line_bands(neutral: Mask, blue: Mask, axis: int,
                parameters: PreprocessingParameters) -> Mask:
    """Projeta pixels neutros e desconta oclusões pelo azul do denominador."""
    votes = neutral.sum(axis=axis)
    visible = (~blue).sum(axis=axis)
    proportion = votes / np.maximum(visible, 1)
    bands = (proportion >= parameters.line_support) & (
        votes >= parameters.minimum_visible_line * neutral.shape[axis]
    )
    runs = _runs(bands)
    if runs:
        typical = float(np.median([end - start for start, end in runs]))
        # Faixas largas de fundo cinza, como as de rótulos, não são linhas.
        for start, end in runs:
            touches_frame = start == 0 or end == len(bands)
            if not touches_frame and end - start > max(2, 2 * typical):
                bands[start:end] = False
    return bands


def _grid_and_frame(neutral: Mask, blue: Mask,
                    parameters: PreprocessingParameters) -> tuple[Mask, Mask]:
    """Separa traços neutros da grade interna e das bordas da plotagem."""
    rows = _line_bands(neutral, blue, 1, parameters)
    columns = _line_bands(neutral, blue, 0, parameters)
    frame = np.zeros_like(neutral)
    for start, end in _runs(rows):
        if start == 0 or end == len(rows):
            frame[start:end] = neutral[start:end]
    for start, end in _runs(columns):
        if start == 0 or end == len(columns):
            frame[:, start:end] = neutral[:, start:end]
    # Restringir a remoção à cor neutra conserva pixels azuis em cruzamentos.
    grid = (rows[:, None] | columns[None, :]) & neutral & ~frame
    return grid, frame
