"""Separa os traçados dos elementos gráficos nas ROIs RGB da Figure1."""

from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import NDArray

from src.segmentation import Box, GraphROI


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
    dark_tick_max_level: int = 140
    seed_width_fraction: float = 0.20
    fragment_gap_fraction: float = 0.015
    fragment_height_fraction: float = 0.04
    branch_gap_fraction: float = 0.04


@dataclass(frozen=True, eq=False)
class PreprocessedGraph:
    """Resultado RGB e máscaras booleanas alinhadas à ROI completa.

    Caixas locais e globais usam (x0, y0, x1, y1) com fim exclusivo.
    As imagens derivadas mantêm os valores RGB dos pixels que preservam.
    """

    original: GraphROI
    plot_bbox: Box
    ruler_bbox: Box
    color_mask: Mask
    candidate_mask: Mask
    grid_mask: Mask
    axis_mask: Mask
    annotation_mask: Mask
    removed_mask: Mask
    trace_mask: Mask
    ambiguous_mask: Mask
    clean: Image
    parameters: PreprocessingParameters
    warnings: tuple[str, ...]

    @property
    def plot_global_bbox(self) -> Box:
        """Translada a área de plotagem para as coordenadas da figura."""
        origin_x, origin_y = self.original.bbox[:2]
        x0, y0, x1, y1 = self.plot_bbox
        return x0 + origin_x, y0 + origin_y, x1 + origin_x, y1 + origin_y

    @property
    def ruler_image(self) -> Image:
        """Expõe a régua RGB original incluindo as marcações nas extremidades."""
        x0, y0, x1, y1 = self.ruler_bbox
        return self.original.image[y0:y1, x0:x1].copy()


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


def _near_component(
    labels: NDArray[np.int32], label: int, box: list[int], retained: Mask,
    gap_x: int, gap_y: int,
) -> bool:
    """Testa continuidade local nos extremos esquerdo e direito do componente."""
    x, y, w, h, _ = box
    for edge, start, end in (
        (x, max(0, x - gap_x - 1), x),
        (x + w - 1, x + w, x + w + gap_x + 1),
    ):
        rows = np.flatnonzero(labels[y:y+h, edge] == label) + y
        for row in rows:
            if retained[max(0, row-gap_y):row+gap_y+1, start:end].any():
                return True
    return False


def _select_trace(
    candidate: Mask, parameters: PreprocessingParameters
) -> tuple[Mask, Mask, tuple[str, ...]]:
    """Seleciona componentes extensos e fragmentos que prolongam a cobertura."""
    _, labels, stats, _ = cv2.connectedComponentsWithStats(
        candidate.astype(np.uint8), connectivity=8
    )
    height, width = candidate.shape
    keep = stats[:, cv2.CC_STAT_WIDTH] >= parameters.seed_width_fraction * width
    keep[0] = False

    if not keep.any():
        warning = "Sem componente com extensão horizontal suficiente. Candidatos preservados."
        return candidate.copy(), candidate.copy(), (warning,)

    retained = keep[labels]
    gap_x = max(1, round(width * parameters.fragment_gap_fraction))
    gap_y = max(1, round(height * parameters.fragment_height_fraction))
    remaining = [(label, box) for label, box in enumerate(stats.tolist()[1:], 1)
                 if not keep[label]]
    remaining.sort(key=lambda item: -item[1][2])
    # Uma extensão recém-aceita pode apoiar outro fragmento numa direção
    # diferente da ordem de rotulagem. Reavalie até a máscara estabilizar.
    while remaining:
        deferred = []
        for label, box in remaining:
            x, y, w, h, _ = box
            vacant = ~retained[:, x:x+w].any(axis=0)
            if vacant.sum() * 2 < w:
                continue
            if _near_component(labels, label, box, retained, gap_x, gap_y):
                retained[y:y+h, x:x+w] |= labels[y:y+h, x:x+w] == label
            else:
                deferred.append((label, box))
        if len(deferred) == len(remaining):
            break
        remaining = deferred

    # Uma ramificação pode pertencer a texto em contato ou a uma oscilação real.
    # Sinalizamos colunas que contêm dois segmentos separados verticalmente.
    min_gap = max(4, round(height * parameters.branch_gap_fraction))
    rows = np.arange(height)[:, None]
    last_pixel = np.maximum.accumulate(np.where(retained, rows, -height), axis=0)
    previous = np.vstack((np.full((1, width), -height), last_pixel[:-1]))
    separated = retained & (previous >= 0) & (rows - previous > min_gap)
    ambiguous_columns = np.zeros(width, dtype=np.bool_)
    for start, end in _runs(separated.any(axis=0)):
        if end - start >= 2:
            ambiguous_columns[start:end] = True
    ambiguous = retained & ambiguous_columns
    warnings = ()
    if ambiguous.any():
        warnings = ("Colunas com segmentos azuis sobrepostos em altura. Examine a máscara de incerteza.",)
    return retained, ambiguous, warnings


def _axis_ticks(dark: Mask) -> Mask:
    """Classifica marcas escuras ligadas à fronteira por oito vizinhos."""
    _, labels = cv2.connectedComponents(dark.astype(np.uint8), connectivity=8)
    border = np.concatenate((labels[0], labels[-1], labels[:, 0], labels[:, -1]))
    on_border = np.zeros(int(labels.max()) + 1, dtype=np.bool_)
    on_border[border] = True
    on_border[0] = False
    return on_border[labels]


def preprocess_graph(roi: GraphROI) -> PreprocessedGraph:
    """Limpa uma ROI do segmentador e mantém o contexto visual para o tempo.

    Requer uma imagem RGB uint8 no leiaute da Figure1 e caixa coerente com
    as dimensões. As máscaras mantêm a forma H × W. O fundo da imagem limpa
    é branco, com os pixels RGB originais onde a máscara final é verdadeira.
    Lança TypeError para tipos inválidos e ValueError para formas inválidas
    ou quando faltam evidências geométricas da área de plotagem.
    """
    if not isinstance(roi, GraphROI):
        raise TypeError("A entrada deve ser uma GraphROI da segmentação.")
    image = roi.image
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8:
        raise TypeError("A imagem deve ser um ndarray RGB uint8.")
    if image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
        raise ValueError("A imagem deve ter forma H × W × 3 e não pode estar vazia.")
    height, width = image.shape[:2]
    if roi.bbox[0] < 0 or roi.bbox[1] < 0 or (roi.width, roi.height) != (width, height):
        raise ValueError("A caixa global é incompatível com a imagem da ROI.")

    parameters = PreprocessingParameters()
    red, green, blue = image.transpose(2, 0, 1)
    maximum = np.maximum(np.maximum(red, green), blue)
    minimum = np.minimum(np.minimum(red, green), blue)
    foreground = minimum < 255
    color = blue.astype(np.int16) - np.maximum(red, green) >= parameters.blue_excess
    neutral = foreground & (maximum - minimum <= parameters.neutral_chroma) & ~color
    structure = neutral & (maximum <= parameters.structure_max_level)
    plot = _plot_box(structure, parameters.frame_support)
    x0, y0, x1, y1 = plot
    interior = np.s_[y0:y1, x0:x1]

    candidate = np.zeros_like(color)
    candidate[interior] = color[interior]
    grid_inside, frame_inside = _grid_and_frame(neutral[interior], color[interior], parameters)
    grid = np.zeros_like(color)
    grid[interior] = grid_inside
    # As margens guardam a escala na ROI original; só a máscara marca sua remoção.
    axes = foreground.copy()
    dark = neutral[interior] & (maximum[interior] <= parameters.dark_tick_max_level)
    axes[interior] = frame_inside | _axis_ticks(dark)
    grid &= ~axes

    trace = np.zeros_like(color)
    ambiguous = np.zeros_like(color)
    trace[interior], ambiguous[interior], warnings = _select_trace(candidate[interior], parameters)
    removed = foreground & ~trace
    annotations = removed & ~axes & ~grid
    clean = np.full_like(image, 255)
    clean[trace] = image[trace]
    original = GraphROI(roi.signal, roi.position, roi.bbox, image.copy())
    return PreprocessedGraph(
        original=original, plot_bbox=plot, ruler_bbox=(0, y1 - 1, width, height),
        color_mask=color, candidate_mask=candidate, grid_mask=grid, axis_mask=axes,
        annotation_mask=annotations, removed_mask=removed, trace_mask=trace,
        ambiguous_mask=ambiguous, clean=clean, parameters=parameters, warnings=warnings,
    )
