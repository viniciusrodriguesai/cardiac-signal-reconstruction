"""Oráculos sintéticos em camadas para a limpeza de gráficos."""

from dataclasses import dataclass

import cv2
import numpy as np
import pytest

from src.preprocessing import preprocess_graph
from src.segmentation import GraphROI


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
