"""Reconhecimento clássico de decimais em réguas com dígitos tabulares."""

from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.correlation import correlate2d
from src.filtering import gaussian_kernel


SYMBOLS = "0123456789.,"
PHASES = 4
BASELINE = 12
GLYPH_ORIGIN = 3
TILE_WIDTH = 13
TILE_HEIGHT = 18


@dataclass(frozen=True)
class DecimalReading:
    """Hipótese de leitura, erro relativo e caixas horizontais dos glifos."""

    text: str
    error: float
    glyph_edges: tuple[int, ...]
    font: str


def _runs(active: np.ndarray) -> list[tuple[int, int]]:
    edges = np.flatnonzero(np.diff(np.r_[False, active, False])).tolist()
    return list(zip(edges[::2], edges[1::2], strict=True))


def ruler_label_regions(ruler: np.ndarray) -> tuple[np.ndarray, tuple[int, int], list[tuple[int, int]]]:
    """Localiza a linha de rótulos e agrupa sua projeção em regiões de texto."""
    if ruler.ndim != 3 or ruler.shape[2] != 3 or ruler.dtype != np.uint8 or ruler.size == 0:
        raise ValueError("A régua deve ser uma imagem RGB uint8 não vazia.")
    gray = cv2.cvtColor(ruler, cv2.COLOR_RGB2GRAY).astype(np.float32)
    # Exclui bordas verticais que atravessam quase toda a régua.
    valid = (gray < 220).mean(axis=0) < 0.8
    dark_counts = ((gray < 215) & valid).sum(axis=1)
    narrow = dark_counts < 0.6 * gray.shape[1]
    peak = dark_counts[narrow].max(initial=0)
    # A cauda da vírgula pode ter pouca tinta. Ela fica na margem de
    # reconhecimento abaixo da faixa usada para estimar a altura dos dígitos.
    text_rows = _runs(narrow & (dark_counts > max(1, 0.015 * gray.shape[1], 0.15 * peak)))
    if not text_rows:
        raise ValueError("A régua não contém uma faixa de texto legível.")
    top, bottom = max(text_rows, key=lambda span: span[1] - span[0])
    if not 5 <= bottom - top <= 12:
        raise ValueError("Altura da faixa de texto incompatível com os modelos.")
    ink = np.maximum(np.median(gray, axis=1)[:, None] - gray, 0)
    ink[:, ~valid] = 0
    ink[:max(0, top - 1)] = 0
    ink[bottom + 1:] = 0
    strokes = _runs((ink[top:bottom] > 24).any(axis=0))
    regions: list[tuple[int, int]] = []
    for left, right in strokes:
        if regions and left - regions[-1][1] <= 4:
            regions[-1] = (regions[-1][0], right)
        else:
            regions.append((left, right))
    return ink, (top, bottom), regions


@lru_cache(maxsize=12)
def glyph_references(font_path: str | None = None) -> tuple[str, np.ndarray, float]:
    """Rasteriza os doze caracteres separadamente, na mesma origem e escala."""
    if font_path is None:
        for name in ("arial.ttf", "LiberationSans-Regular.ttf"):
            try:
                font = ImageFont.truetype(name, 100)
                break
            except OSError:
                continue
        else:
            font = ImageFont.load_default(100)
    else:
        font = ImageFont.truetype(font_path, 100)
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    advance = draw.textlength("0", font=font)
    cap = -draw.textbbox((0, 0), "0", font=font, anchor="ls")[1]
    scale = PHASES * np.array([5.5 / advance, 8.5 / cap])
    transform = np.array([
        [scale[0], 0, GLYPH_ORIGIN * PHASES - 32 * scale[0]],
        [0, scale[1], BASELINE * PHASES - 110 * scale[1]],
    ])
    # O modelo reproduz a dispersão da tinta no raster. A suavização é
    # separável, usando a mesma correlação espacial do restante do projeto.
    weights = gaussian_kernel((1, 15), sigma=0.53 * PHASES)
    tiles = []
    for symbol in SYMBOLS:
        glyph = Image.new("L", (160, 150))
        ImageDraw.Draw(glyph).text((32, 110), symbol, font=font, fill=255, anchor="ls")
        raster = cv2.warpAffine(
            np.asarray(glyph, dtype=np.float32) / 255,
            transform, (TILE_WIDTH * PHASES, TILE_HEIGHT * PHASES),
            flags=cv2.INTER_AREA,
        )
        tiles.append(correlate2d(correlate2d(raster, weights), weights.T))
    references = np.asarray(tiles, dtype=np.float32)
    references.setflags(write=False)
    return font.getname()[0], references, draw.textlength(".", font=font) / advance


@lru_cache(maxsize=24)
def _template_bank(text_height: int, font_path: str | None) -> list[tuple[float, float, np.ndarray]]:
    _, references, separator_advance = glyph_references(font_path)
    templates = []
    for width in np.arange(round(text_height * 0.58 * 4) / 4, text_height * 0.75 + 0.01, 0.25):
        for height in np.arange(text_height - 1, text_height + 0.51, 0.5):
            sx, sy = width / 5.5, height / 8.5
            transform = np.array([
                [sx, 0, GLYPH_ORIGIN * PHASES * (1 - sx)],
                [0, sy, BASELINE * PHASES * (1 - sy)],
            ])
            scaled = np.stack([
                cv2.warpAffine(model, transform, (TILE_WIDTH * PHASES, TILE_HEIGHT * PHASES))
                for model in references
            ])
            # Média da área de cada pixel para as quatro fases em x e y.
            phases = np.stack([
                scaled[:, py:py + 17 * PHASES, px:px + 12 * PHASES]
                .reshape(len(SYMBOLS), 17, PHASES, 12, PHASES).mean(axis=(2, 4))
                for px in range(PHASES) for py in range(PHASES)
            ]).reshape(PHASES, PHASES, len(SYMBOLS), 17, 12)
            templates.append((width, separator_advance, phases))
    return templates


def _glyph_costs(padded, templates, rows, bases, origins, advance, first, last, symbols):
    """Compara a tinta observada em uma célula com cada modelo permitido."""
    phase = -origins % PHASES
    starts = -(-origins // PHASES)
    offsets = np.arange(-1, 9)
    model = templates[phase[:, None], bases[:, None], symbols][:, :, :, GLYPH_ORIGIN + offsets]
    observed = padded[rows[:, :, None], starts[:, None, None] + offsets + 16]
    centers = offsets + phase[:, None] / PHASES + 0.5
    left = np.ones_like(centers, dtype=bool) if first else centers >= 0
    right = np.ones_like(centers, dtype=bool) if last else centers < advance
    active = left & right
    model *= active[:, None, None, :]
    observed *= active[:, None, :]
    dot = np.einsum("nsyx,nyx->ns", model, observed)
    model_energy = np.einsum("nsyx,nsyx->ns", model, model)
    observed_energy = np.einsum("nyx,nyx->n", observed, observed)
    return observed_energy[:, None] - dot**2 / (model_energy + 1e-7)


def recognize_decimal(
    ink: np.ndarray,
    text_rows: tuple[int, int],
    region: tuple[int, int],
    *,
    font_path: str | None = None,
) -> tuple[DecimalReading, ...]:
    """Ordena hipóteses de decimais positivos por erro da imagem reconstruída.

    Busca de 2 a 6 dígitos, com um ponto ou uma vírgula entre dígitos.
    A largura, a posição do separador e as fases são estimadas da imagem.
    """
    top, bottom = text_rows
    left, right = region
    region_width = right - left
    if ink.ndim != 2 or not (0 <= top < bottom <= ink.shape[0] and 0 <= left < right <= ink.shape[1]):
        raise ValueError("A região de leitura deve estar dentro da imagem de tinta.")
    if not 5 <= bottom - top <= 12 or not 7 <= region_width <= 65:
        return ()
    padded = np.pad(np.asarray(ink, dtype=np.float32), 16)
    focus = np.arange(left - 2, right + 2)
    valid_focus = (focus >= 0) & (focus < ink.shape[1])
    focus = focus[valid_focus]
    start_grid = np.arange(left * PHASES - 7, left * PHASES + 4)
    base_grid = np.arange(bottom * PHASES - 4, bottom * PHASES + 7)
    origins, baselines = (grid.ravel() for grid in np.meshgrid(start_grid, base_grid))
    phases_y = -baselines % PHASES
    rows = -(-baselines[:, None] // PHASES) + np.arange(-BASELINE, 5) + 16
    observed = padded[rows[:, :, None], focus + 16]
    observed_energy = np.einsum("nyx,nyx->n", observed, observed)
    if not observed_energy.any():
        return ()
    layouts = []
    for width, ratio, templates in _template_bank(bottom - top, font_path):
        separator = width * ratio
        for digits in range(2, 7):
            extent = width * digits + separator
            if not region_width - 0.75 <= extent <= region_width + 2.25:
                continue
            for split in range(1, digits):
                advances = [width] * split + [separator] + [width] * (digits - split)
                starts = origins[None, :] + np.rint(PHASES * np.r_[0, np.cumsum(advances[:-1])]).astype(int)[:, None]
                symbols = [np.arange(10) if i != split else np.arange(10, 12)
                           for i in range(len(advances))]
                costs = [
                    _glyph_costs(padded, templates, rows, phases_y, start, advance,
                                 i == 0, i == digits, symbols[i])
                    for i, (start, advance) in enumerate(zip(starts, advances, strict=True))
                ]
                total = np.sum([cost.min(axis=1) for cost in costs], axis=0)
                for index in np.argsort(total, kind="stable")[:2]:
                    layouts.append((total[index], index, starts[:, index], extent, symbols,
                                    [cost[index] for cost in costs], templates))

    font = glyph_references(font_path)[0]
    hypotheses: dict[str, DecimalReading] = {}
    for _, index, starts, extent, symbols, costs, templates in sorted(layouts, key=lambda row: row[0])[:28]:
        best_symbols = np.array([cost.argmin() for cost in costs])
        combinations = [best_symbols]
        for i, cost in enumerate(costs):
            for alternative in np.argsort(cost)[1:3]:
                choice = best_symbols.copy()
                choice[i] = alternative
                combinations.append(choice)
        combinations = np.asarray(combinations)
        word_images = np.zeros((len(combinations), 17, focus.size), dtype=np.float32)
        for i, start in enumerate(starts):
            dest = focus - (-(-start // PHASES) - GLYPH_ORIGIN)
            active = (dest >= 0) & (dest < 12)
            template = templates[-start % PHASES, phases_y[index]]
            chosen = symbols[i][combinations[:, i]]
            word_images[:, :, active] += template[chosen][:, :, dest[active]]
        dot = np.einsum("nyx,yx->n", word_images, observed[index])
        energy = np.einsum("nyx,nyx->n", word_images, word_images)
        errors = 1 - dot**2 / (energy * observed_energy[index] + 1e-7)
        edges = tuple(int(round(value)) for value in np.r_[starts / PHASES, starts[0] / PHASES + extent])
        for error, choice in zip(errors, combinations, strict=True):
            text = "".join(SYMBOLS[allowed[code]] for allowed, code in zip(symbols, choice, strict=True))
            number = text.replace(",", ".")
            if number not in hypotheses or error < hypotheses[number].error:
                hypotheses[number] = DecimalReading(text, float(error), edges, font)
    return tuple(sorted(hypotheses.values(), key=lambda item: item.error)[:12])
