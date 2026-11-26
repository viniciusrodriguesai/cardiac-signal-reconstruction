"""Valida o isolamento dos painéis sem usar as saídas como referência."""

from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src.segmentation import segment_graphs


SYNTHETIC_BOXES = ((18, 9, 150, 59), (8, 75, 146, 126), (21, 140, 155, 184))
EXPECTED_SIGNALS = ("normal", "still", "vsd")
FIGURE_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "Figure1.png"
FIGURE_SHA256 = "46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b"
# Referências medidas pela transição painel/margem da figura original.
REFERENCE_BOXES = ((10, 5, 701, 248), (10, 276, 701, 504), (9, 531, 700, 759))


def _draw_panels(boxes):
    """Desenha painéis de geometria conhecida, com régua abaixo da plotagem."""
    image = np.full((270, 166, 3), 255, dtype=np.uint8)
    for index, (x0, y0, x1, y1) in enumerate(boxes):
        image[y0:y1, (x0, x1 - 1)] = 180
        image[y0:y1 - 8:10, x0:x1] = 207
        image[y0:y1 - 8, x0:x1:17] = 207
        image[y1 - 8:y1, x0:x1] = 238
        image[y1 - 6:y1 - 2, x0 + 4:x1:17] = 100
        columns = np.arange(x0 + 1, x1 - 1)
        rows = y0 + 20 + (columns // (index + 2)) % 10
        image[rows, columns] = (50, 60, 180)
    # Marcas externas, inclusive um elemento azul sem estrutura de painel.
    image[66:68, 67:88] = 140
    image[194:196, 15:151] = (50, 60, 180)
    return image


@pytest.fixture
def synthetic_image():
    """Cria três gráficos sem depender dos materiais restritos."""
    return _draw_panels(SYNTHETIC_BOXES)


def _assert_roi_contract(image, regions):
    """Confere ordem, limites, dimensões e igualdade integral de pixels."""
    height, width = image.shape[:2]
    assert tuple(roi.signal for roi in regions) == EXPECTED_SIGNALS
    assert tuple(roi.position for roi in regions) == (0, 1, 2)
    previous_bottom = 0
    for roi in regions:
        x0, y0, x1, y1 = roi.bbox
        assert 0 <= x0 < x1 <= width
        assert previous_bottom <= y0 < y1 <= height
        assert (roi.width, roi.height) == (x1 - x0, y1 - y0)
        assert roi.image.shape == (roi.height, roi.width, 3)
        np.testing.assert_array_equal(roi.image, image[y0:y1, x0:x1])
        previous_bottom = y1


def test_detects_panels_and_preserves_their_pixels(synthetic_image):
    original = synthetic_image.copy()
    synthetic_image.flags.writeable = False
    regions = segment_graphs(synthetic_image)
    assert tuple(roi.bbox for roi in regions) == SYNTHETIC_BOXES
    _assert_roi_contract(original, regions)
    np.testing.assert_array_equal(synthetic_image, original)
    for roi in regions:
        assert not np.shares_memory(roi.image, synthetic_image)
        # A faixa da régua e a primeira marca permanecem no recorte.
        assert roi.image[-2, 3].tolist() == [238, 238, 238]
        assert roi.image[-5, 4].tolist() == [100, 100, 100]


def test_detection_is_reproducible(synthetic_image):
    first = segment_graphs(synthetic_image)
    second = segment_graphs(synthetic_image)
    assert first == second
    for left, right in zip(first, second, strict=True):
        np.testing.assert_array_equal(left.image, right.image)


@pytest.mark.parametrize("shape", [(0, 5, 3), (1, 0, 3), (3, 3), (3, 3, 1), (3, 3, 4)])
def test_rejects_empty_or_non_rgb_images(shape):
    with pytest.raises(ValueError, match="forma"):
        segment_graphs(np.zeros(shape, dtype=np.uint8))


@pytest.mark.parametrize(
    "image", [None, [[[0, 0, 0]]], np.zeros((5, 5, 3), dtype=np.float32)],
    ids=["none", "list", "float32"],
)
def test_rejects_invalid_image_types(image):
    with pytest.raises(TypeError, match="uint8"):
        segment_graphs(image)


@pytest.mark.parametrize("count", [0, 1, 2, 4])
def test_rejects_wrong_panel_counts(count):
    boxes = (*SYNTHETIC_BOXES, (18, 207, 150, 260))
    with pytest.raises(ValueError, match=f"encontrados {count} candidatos"):
        segment_graphs(_draw_panels(boxes[:count]))


def test_rejects_ambiguous_vertical_order():
    boxes = ((6, 9, 77, 51), (87, 31, 158, 73), (21, 121, 110, 165))
    with pytest.raises(ValueError, match="sobreposição vertical"):
        segment_graphs(_draw_panels(boxes))


@pytest.mark.parametrize("top,left", [(7, 63), (53, 3)])
def test_translates_boxes_with_asymmetric_margins(synthetic_image, top, left):
    padded = np.pad(synthetic_image, ((top, 19), (left, 31), (0, 0)), constant_values=255)
    expected = tuple(
        (x0 + left, y0 + top, x1 + left, y1 + top) for x0, y0, x1, y1 in SYNTHETIC_BOXES
    )
    regions = segment_graphs(padded)
    assert tuple(roi.bbox for roi in regions) == expected
    _assert_roi_contract(padded, regions)


def test_detects_scaled_synthetic_geometry(synthetic_image):
    scaled = synthetic_image.repeat(2, axis=0).repeat(2, axis=1)
    expected = tuple(tuple(2 * edge for edge in box) for box in SYNTHETIC_BOXES)
    regions = segment_graphs(scaled)
    assert tuple(roi.bbox for roi in regions) == expected
    _assert_roi_contract(scaled, regions)


@pytest.fixture(scope="module")
def official_image():
    """Carrega o anexo local e verifica sua identidade antes de usá-lo."""
    if not FIGURE_PATH.is_file():
        pytest.skip("Figure1.png oficial não está instalada em data/raw/.")
    assert sha256(FIGURE_PATH.read_bytes()).hexdigest() == FIGURE_SHA256
    with Image.open(FIGURE_PATH) as figure:
        assert figure.format == "PNG"
        assert figure.mode == "RGB"
        return np.array(figure)


def test_official_panels_match_reference_and_preserve_original(official_image):
    original = official_image.copy()
    first = segment_graphs(official_image)
    second = segment_graphs(official_image)
    _assert_roi_contract(original, first)
    _assert_roi_contract(original, second)
    assert first == second
    np.testing.assert_array_equal(official_image, original)

    for region, reference in zip(first, REFERENCE_BOXES, strict=True):
        x0, y0, x1, y1 = region.bbox
        rx0, ry0, rx1, ry1 = reference
        intersection = max(0, min(x1, rx1) - max(x0, rx0)) * max(
            0, min(y1, ry1) - max(y0, ry0)
        )
        reference_area = (rx1 - rx0) * (ry1 - ry0)
        union = region.width * region.height + reference_area - intersection
        assert intersection / union >= 0.99
        assert intersection / reference_area >= 0.99
        assert all(abs(a - b) <= 2 for a, b in zip(region.bbox, reference, strict=True))


@pytest.mark.parametrize("factor", [0.90, 1.10])
def test_detects_official_panels_after_bilinear_resize(official_image, factor):
    height, width = official_image.shape[:2]
    size = (round(width * factor), round(height * factor))
    resized = np.array(
        Image.fromarray(official_image).resize(size, Image.Resampling.BILINEAR)
    )
    regions = segment_graphs(resized)
    _assert_roi_contract(resized, regions)
    # A interpolação pode ligar ao quadro o fragmento de texto próximo ao topo.
    # Aceitar até 7 px para esta perturbação, usando a referência redimensionada.
    scales = (size[0] / width, size[1] / height) * 2
    for roi, reference in zip(regions, REFERENCE_BOXES, strict=True):
        expected = tuple(round(edge * scale) for edge, scale in zip(reference, scales))
        assert max(abs(a - b) for a, b in zip(roi.bbox, expected, strict=True)) <= 7
