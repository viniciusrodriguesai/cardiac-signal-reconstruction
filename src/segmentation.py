"""Localiza os painéis cardíacos pela estrutura e pela distribuição do azul."""

from dataclasses import dataclass, field

import cv2
import numpy as np
from numpy.typing import NDArray


SIGNAL_NAMES = ("normal", "still", "vsd")
WHITE_LEVEL = 255
NEUTRAL_TOLERANCE = 12
BLUE_EXCESS = 22
CONNECTIVITY = 8
MIN_WIDTH_FRACTION = 0.25
MIN_ASPECT_RATIO = 1.5
MAX_ASPECT_RATIO = 6.0
MIN_COMPONENT_DENSITY = 0.05
MIN_BLUE_COLUMN_FRACTION = 0.65

Box = tuple[int, int, int, int]


@dataclass(frozen=True)
class GraphROI:
    """Guarda o sinal, seu índice vertical, a caixa original e uma cópia RGB.

    A caixa (x0, y0, x1, y1) tem origem no canto superior esquerdo, índices
    a partir de zero e limites finais exclusivos. A posição vertical é 0,
    1 ou 2, de cima para baixo.
    """

    signal: str
    position: int
    bbox: Box
    image: NDArray[np.uint8] = field(repr=False, compare=False)

    @property
    def width(self) -> int:
        """Retorna a largura em pixels."""
        return self.bbox[2] - self.bbox[0]

    @property
    def height(self) -> int:
        """Retorna a altura em pixels."""
        return self.bbox[3] - self.bbox[1]


def _masks(image: NDArray[np.uint8]) -> tuple[NDArray[np.bool_], NDArray[np.bool_]]:
    """Separa estruturas quase neutras do branco e detecta excesso de azul."""
    red, green, blue = image.transpose(2, 0, 1)
    maximum = np.maximum(np.maximum(red, green), blue)
    minimum = np.minimum(np.minimum(red, green), blue)
    neutral = (maximum < WHITE_LEVEL) & (maximum - minimum <= NEUTRAL_TOLERANCE)
    # O excesso pode ser negativo; converter antes da subtração evita uint8 modular.
    blue_mask = blue.astype(np.int16) - np.maximum(red, green) >= BLUE_EXCESS
    return neutral, blue_mask


def _candidate_boxes(
    neutral: NDArray[np.bool_], blue: NDArray[np.bool_]
) -> list[Box]:
    """Mede componentes da estrutura e verifica a extensão horizontal do azul."""
    _, _, stats, _ = cv2.connectedComponentsWithStats(
        neutral.astype(np.uint8), connectivity=CONNECTIVITY
    )
    minimum_width = MIN_WIDTH_FRACTION * neutral.shape[1]
    boxes = []
    # A primeira linha descreve o fundo da máscara.
    for x, y, width, height, area in stats[1:].tolist():
        if width < minimum_width or not MIN_ASPECT_RATIO <= width / height <= MAX_ASPECT_RATIO:
            continue
        if area < MIN_COMPONENT_DENSITY * width * height:
            continue
        x1, y1 = x + width, y + height
        # Cada coluna conta uma vez, mesmo quando contém vários pixels azuis.
        blue_columns = np.count_nonzero(blue[y:y1, x:x1].any(axis=0))
        if blue_columns / width >= MIN_BLUE_COLUMN_FRACTION:
            boxes.append((x, y, x1, y1))
    return sorted(boxes, key=lambda box: box[1])


def segment_graphs(image: NDArray[np.uint8]) -> tuple[GraphROI, ...]:
    """Isola os três painéis de uma imagem RGB uint8 no leiaute da Figure1.

    A entrada deve ser um ndarray H × W × 3 com pelo menos um pixel, em RGB.
    As ROIs incluem o interior da plotagem, a escala e os rótulos do painel.
    A saída segue a ordem vertical oficial Normal, Still e VSD. Atribui-se
    o nome pela posição, conforme a legenda do professor.

    Gera TypeError para entradas que não sejam arrays uint8 e ValueError
    para forma inválida, imagem vazia ou detecção insuficiente ou ambígua.
    """
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8:
        raise TypeError("A imagem deve ser um ndarray RGB de tipo uint8.")
    if image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
        raise ValueError("A imagem deve ter forma H × W × 3 e não pode estar vazia.")

    boxes = _candidate_boxes(*_masks(image))
    if len(boxes) != len(SIGNAL_NAMES):
        raise ValueError(f"Esperados três gráficos; encontrados {len(boxes)} candidatos.")
    if any(above[3] > below[1] for above, below in zip(boxes, boxes[1:])):
        raise ValueError("Candidatos com sobreposição vertical; ordem ambígua.")

    return tuple(
        GraphROI(signal, position, (x0, y0, x1, y1), image[y0:y1, x0:x1].copy())
        for position, (signal, (x0, y0, x1, y1)) in enumerate(
            zip(SIGNAL_NAMES, boxes, strict=True)
        )
    )
