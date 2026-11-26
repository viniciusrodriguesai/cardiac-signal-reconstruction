"""Oráculos sintéticos em camadas para a limpeza de gráficos."""

from dataclasses import dataclass

import cv2
import numpy as np
import pytest

from src.preprocessing import preprocess_graph
from src.segmentation import GraphROI, segment_graphs
from tests.test_segmentation import official_image


BLUE = (35, 41, 191)
PLOT = (20, 8, 221, 104)


@dataclass
class Scene:
    """Camadas de referência compõem a entrada por sobreposição em RGB."""

    trace: np.ndarray
    grid: np.ndarray
    axes: np.ndarray
    blue_text: np.ndarray
    dark_text: np.ndarray

    def roi(self):
        """Renderiza a curva por cima da grade, dos eixos e das anotações."""
        h, w = self.trace.shape
        rgb = np.full((h, w, 3), 255, dtype=np.uint8)
        for layer, value in (
            (self.grid, (212, 212, 212)), (self.axes, (35, 35, 35)),
            (self.dark_text, (24, 24, 24)), (self.blue_text, BLUE), (self.trace, BLUE),
        ):
            rgb[layer.astype(bool)] = value
        return GraphROI("normal", 0, (31, 42, 31+w, 42+h), rgb)


@pytest.fixture
def scene():
    """Gera linha de 1 px, transientes e oscilações com grade sob o traçado."""
    layers = [np.zeros((120, 240), np.uint8) for _ in range(5)]
    scene = Scene(*layers)
    cv2.rectangle(scene.axes, (20, 8), (220, 103), 1, 1)
    scene.axes[100:109, 30] = 1
    scene.axes[68, 16:24] = 1
    for y in (31, 55, 79):
        scene.grid[y, 21:220] = 1
    for x in (58, 96, 134, 172, 210):
        scene.grid[9:103, x] = 1
    points = [(20, 62), (45, 62), (60, 60), (62, 15), (65, 91), (70, 60)]
    points.extend((x, 60 + 10 * (-1)**x) for x in range(104, 138))
    points.extend([(142, 62), (220, 62)])
    cv2.polylines(scene.trace, [np.array(points, np.int32)], False, 1, 1, cv2.LINE_8)
    cv2.putText(scene.blue_text, "S1", (120, 25), cv2.FONT_HERSHEY_SIMPLEX, .45, 1)
    cv2.putText(scene.dark_text, "1.0", (18, 117), cv2.FONT_HERSHEY_SIMPLEX, .35, 1)
    cv2.putText(scene.dark_text, "1.5", (203, 117), cv2.FONT_HERSHEY_SIMPLEX, .35, 1)
    cv2.putText(scene.dark_text, "SM", (164, 28), cv2.FONT_HERSHEY_SIMPLEX, .4, 1)
    return scene


@pytest.mark.parametrize("direction,coordinate", [("horizontal", 55), ("vertical", 58)])
def test_removes_grid_and_keeps_the_overdrawn_curve(scene, direction, coordinate):
    result = preprocess_graph(scene.roi())
    region = np.s_[coordinate, :] if direction == "horizontal" else np.s_[:, coordinate]
    legitimate = scene.trace[region].astype(bool)
    visible_grid = scene.grid[region].astype(bool) & ~legitimate
    assert legitimate.any()
    assert visible_grid.any()
    assert result.grid_mask[region][visible_grid].all()
    assert not result.trace_mask[region][visible_grid].any()
    assert result.trace_mask[region][legitimate].all()


def test_removes_axes_ticks_numbers_and_black_annotation(scene):
    result = preprocess_graph(scene.roi())
    visible_axes = scene.axes.astype(bool) & ~scene.trace.astype(bool)
    assert result.plot_bbox == PLOT
    assert result.axis_mask[visible_axes].all()
    assert result.axis_mask[103:109, 30].all()
    assert result.annotation_mask[scene.dark_text.astype(bool) & ~result.axis_mask].all()
    assert (result.clean[scene.dark_text.astype(bool)] == 255).all()


def test_removes_blue_text_of_the_same_rgb_as_the_curve(scene):
    result = preprocess_graph(scene.roi())
    text = scene.blue_text.astype(bool)
    assert text.any()
    assert result.candidate_mask[text].all()
    assert result.annotation_mask[text].all()
    assert not result.trace_mask[text].any()


def test_keeps_exact_pixels_at_peaks_valleys_and_fast_oscillations(scene):
    result = preprocess_graph(scene.roi())
    truth = scene.trace.astype(bool)
    assert result.trace_mask[15, 62]
    assert result.trace_mask[91, 65]
    np.testing.assert_array_equal(result.trace_mask[:, 104:138], truth[:, 104:138])
    np.testing.assert_array_equal(result.trace_mask, truth)


def test_diagonal_with_pixel_wide_strokes_survives(scene):
    scene.trace.fill(0)
    scene.trace[33, 20:100] = 1
    for step in range(21):
        scene.trace[33 + step, 99 + step] = 1
    scene.trace[53, 119:221] = 1
    np.testing.assert_array_equal(preprocess_graph(scene.roi()).trace_mask, scene.trace)


def test_compares_complete_mask_to_independent_layers(scene):
    result = preprocess_graph(scene.roi())
    truth = scene.trace.astype(bool)
    graphics = (scene.grid | scene.axes | scene.blue_text | scene.dark_text).astype(bool) & ~truth
    assert (result.trace_mask & truth).sum() / truth.sum() >= .99
    assert (result.removed_mask & graphics).sum() / graphics.sum() >= .99
    np.testing.assert_array_equal(result.trace_mask.any(0), truth.any(0))


def test_keeps_small_disconnected_fragments_that_continue_the_trace(scene):
    scene.trace.fill(0)
    scene.trace[62, 20:87] = 1
    scene.trace[61, 88:92] = 1
    scene.trace[61, 94] = 1
    scene.trace[62, 96:221] = 1
    np.testing.assert_array_equal(preprocess_graph(scene.roi()).trace_mask, scene.trace)


def test_rejects_nearby_but_detached_text(scene):
    scene.blue_text.fill(0)
    scene.blue_text[56, 161:171] = 1
    scene.blue_text[57:61, 165] = 1
    result = preprocess_graph(scene.roi())
    assert (result.candidate_mask & scene.blue_text).any()
    np.testing.assert_array_equal(result.trace_mask, scene.trace)


def test_contact_with_text_preserves_the_trace_and_flags_uncertainty(scene):
    scene.blue_text.fill(0)
    scene.blue_text[43, 157:172] = 1
    scene.blue_text[43:63, 165] = 1
    result = preprocess_graph(scene.roi())
    assert result.trace_mask[scene.trace.astype(bool)].all()
    assert result.ambiguous_mask[43, 160]
    assert result.warnings


def test_rejects_isolated_blue_and_neutral_noise_away_from_trace(scene):
    roi = scene.roi()
    rng = np.random.default_rng(9985)
    for x, y in zip(rng.integers(70, 100, 80), rng.integers(12, 45, 80), strict=True):
        roi.image[y, x] = BLUE if x % 2 else (132, 132, 132)
    np.testing.assert_array_equal(preprocess_graph(roi).trace_mask, scene.trace)


def test_handles_asymmetric_margins_and_preserves_global_coordinates(scene):
    roi = scene.roi()
    image = np.pad(roi.image, ((19, 3), (7, 38), (0, 0)), constant_values=255)
    moved = GraphROI("normal", 0, (12, 38, 12 + image.shape[1], 38 + image.shape[0]), image)
    result = preprocess_graph(moved)
    assert result.plot_bbox == (27, 27, 228, 123)
    assert result.plot_global_bbox == (39, 65, 240, 161)
    np.testing.assert_array_equal(result.trace_mask[19:-3, 7:-38], scene.trace)


def test_results_are_repeatable_and_own_copies_of_the_original(scene):
    roi = scene.roi()
    expected = roi.image.copy()
    roi.image.flags.writeable = False
    first = preprocess_graph(roi)
    second = preprocess_graph(roi)
    for name in ("trace_mask", "grid_mask", "axis_mask", "annotation_mask", "clean"):
        np.testing.assert_array_equal(getattr(first, name), getattr(second, name))
    np.testing.assert_array_equal(roi.image, expected)
    np.testing.assert_array_equal(first.original.image, expected)
    assert not np.shares_memory(first.original.image, roi.image)
    np.testing.assert_array_equal(first.clean[first.trace_mask], expected[first.trace_mask])
    assert (first.clean[~first.trace_mask] == 255).all()


def test_keeps_both_time_labels_in_an_independent_rgb_copy(scene):
    roi = scene.roi()
    result = preprocess_graph(roi)
    assert result.ruler_bbox == (0, 103, 240, 120)
    np.testing.assert_array_equal(result.ruler_image, roi.image[103:])
    assert (result.ruler_image[-10:, :40] < 255).any()
    assert (result.ruler_image[-10:, 203:] < 255).any()
    ruler = result.ruler_image
    ruler[:] = 255
    assert (result.ruler_image < 255).any()


@pytest.mark.parametrize(
    "entry,error",
    [
        (None, TypeError),
        (GraphROI("normal", 0, (0, 0, 3, 2), np.zeros((2, 3, 3))), TypeError),
        (GraphROI("normal", 0, (0, 0, 3, 2), np.zeros((2, 3), np.uint8)), ValueError),
        (GraphROI("normal", 0, (0, 0, 0, 2), np.zeros((2, 0, 3), np.uint8)), ValueError),
        (GraphROI("normal", 0, (0, 0, 4, 2), np.zeros((2, 3, 3), np.uint8)), ValueError),
        (GraphROI("normal", 0, (0, 0, 5, 7), np.full((7, 5, 3), 255, np.uint8)), ValueError),
    ],
)
def test_rejects_invalid_inputs_or_missing_frame(entry, error):
    with pytest.raises(error):
        preprocess_graph(entry)


@pytest.mark.parametrize("direction", [1, -1])
def test_keeps_a_chain_of_disconnected_fragments_in_either_direction(scene, direction):
    scene.trace.fill(0)
    scene.trace[62, 20:23] = 1
    scene.trace[62, 25:28] = 1
    scene.trace[62, 30:221] = 1
    scene.trace[:, 20:221] = scene.trace[:, 20:221][:, ::direction]
    np.testing.assert_array_equal(preprocess_graph(scene.roi()).trace_mask, scene.trace)


# Pontos de controle inspecionados no RGB original, em (x, y) local.
# Cada grupo inclui linha de base, transientes e trechos mais densos.
OFFICIAL_POINTS = (
    ("normal", [(56, 114), (197, 32), (201, 167), (533, 10), (541, 179), (651, 114)],
     [(153, 44), (493, 39), (309, 78)], [(80, 29), (72, 143), (89, 12), (422, 60)]),
    ("still", [(54, 107), (180, 62), (193, 134), (541, 162), (547, 62),
               (296, 99), (304, 126), (654, 107)],
     [(166, 46), (281, 65), (528, 47)], [(80, 28), (72, 133), (89, 12), (423, 60)]),
    ("vsd", [(50, 106), (100, 74), (103, 147), (189, 179), (345, 17),
             (348, 192), (402, 54), (422, 131), (511, 53), (514, 155), (651, 105)],
     [(94, 44), (271, 42), (498, 38)], [(80, 27), (72, 133), (87, 12), (420, 60)]),
)


@pytest.mark.parametrize("signal,trace_points,text_points,grid_points", OFFICIAL_POINTS,
                         ids=("Normal", "Still", "VSD"))
def test_official_annotations_and_trace_landmarks(
    official_image, signal, trace_points, text_points, grid_points,
):
    roi = next(region for region in segment_graphs(official_image) if region.signal == signal)
    result = preprocess_graph(roi)
    np.testing.assert_array_equal(result.original.image, roi.image)
    for x, y in trace_points:
        assert result.trace_mask[y, x]
        np.testing.assert_array_equal(result.clean[y, x], roi.image[y, x])
    for x, y in text_points:
        assert result.annotation_mask[y, x]
        assert (result.clean[y, x] == 255).all()
    for x, y in grid_points:
        assert result.grid_mask[y, x]
        assert (result.clean[y, x] == 255).all()

    x0, _, x1, _ = result.plot_bbox
    occupied = np.flatnonzero(result.trace_mask[:, x0:x1].any(axis=0))
    assert len(occupied) / (x1 - x0) >= .99
    assert np.diff(occupied).max() <= 4
    _, ruler_top, _, _ = result.ruler_bbox
    np.testing.assert_array_equal(result.ruler_image, roi.image[ruler_top:])
    # Amostras da escala lateral e da faixa da régua que continuam na ROI.
    assert result.axis_mask[20, 10] and result.axis_mask[-10, 30]
    assert (result.clean[-8:, :] == 255).all()
