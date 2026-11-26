"""Valida o isolamento dos painéis sem usar as saídas como referência."""

import numpy as np
import pytest

from src.segmentation import segment_graphs


SYNTHETIC_BOXES = ((18, 9, 150, 59), (8, 75, 146, 126), (21, 140, 155, 184))
EXPECTED_SIGNALS = ("normal", "still", "vsd")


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
