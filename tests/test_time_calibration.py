"""Oráculos independentes para leitura da régua, calibração e sinais temporais."""

from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from src.decimal_recognition import DecimalReading, recognize_decimal, ruler_label_regions
from src.preprocessing import preprocess_graph
from src.segmentation import segment_graphs
from src.signal_extraction import TimeCalibration, extract_waveform, resample_calibrated_waveform, resample_signal
from src.time_calibration import TimeMarker, associate_label_regions, calibrate_time_ruler, fit_time_axis, grid_marker_positions


def _synthetic_label(text: str, cap: int, width_factor: float) -> np.ndarray:
    """Renderiza a palavra inteira, com deslocamento e área de pixel próprios."""
    try:
        font = ImageFont.truetype("arial.ttf", 104)
    except OSError:
        font = ImageFont.load_default(104)
    canvas = Image.new("L", (490, 135), 245)
    draw = ImageDraw.Draw(canvas)
    draw.text((50, 106), text, font=font, fill=12, anchor="ls")
    height = -draw.textbbox((0, 0), "0", font=font, anchor="ls")[1]
    raster = cv2.resize(np.asarray(canvas), None, fx=cap / height * width_factor,
                        fy=cap / height, interpolation=cv2.INTER_AREA)
    return np.repeat(raster[:, :, None], 3, axis=2)


@pytest.mark.parametrize(("text", "cap", "width_factor"), [
    ("27.04", 9, 0.89),
    ("8,693", 10, 0.86),
    ("5.12", 8, 0.90),
])
def test_recognizes_all_digits_across_arbitrary_decimals_and_both_separators(text, cap, width_factor):
    rgb = _synthetic_label(text, cap, width_factor)
    ink, rows, regions = ruler_label_regions(rgb)
    assert len(regions) == 1
    reading = recognize_decimal(ink, rows, regions[0])[0]
    assert reading.text == text
    assert reading.error < 0.24
    assert len(reading.glyph_edges) == len(text) + 1
    assert all(b > a for a, b in zip(reading.glyph_edges, reading.glyph_edges[1:]))


def test_rejects_blank_ruler_and_returns_no_ocr_for_empty_ink():
    with pytest.raises(ValueError, match="texto legível"):
        ruler_label_regions(np.full((15, 100, 3), 245, dtype=np.uint8))
    assert recognize_decimal(np.zeros((15, 100)), (2, 10), (3, 25)) == ()


def _marker(x: float, *readings: str) -> TimeMarker:
    labels = tuple(DecimalReading(text, 0.1 + index * 0.01, (), "synthetic")
                   for index, text in enumerate(readings))
    return TimeMarker(x, (int(x) - 3, int(x) + 4), labels)


def test_grid_finds_symmetric_centers_and_associates_offset_labels():
    grid = np.zeros((35, 212), dtype=bool)
    for x in (43, 83, 123, 163):
        grid[:, x - 1:x + 2] = True
    positions = grid_marker_positions(grid, (3, 0, 204, 35))
    np.testing.assert_allclose(positions, [3, 43, 83, 123, 163, 203], atol=1e-10)
    rectangles = [(1, 7), (37, 45), (83, 91), (98, 107), (127, 135), (162, 170), (197, 205)]
    assert associate_label_regions(positions, rectangles) == [box for i, box in enumerate(rectangles) if i != 3]
    with pytest.raises(ValueError, match="mesma marca"):
        associate_label_regions(positions, [(40, 42), (44, 47)])


def test_grid_rejects_inconsistent_positions():
    grid = np.zeros((35, 212), dtype=bool)
    grid[:, [43, 83, 130, 163]] = True
    with pytest.raises(ValueError, match="espaçamento"):
        grid_marker_positions(grid, (3, 0, 204, 35))


def test_fits_progression_and_accepts_only_supported_ocr_alternatives():
    markers = (
        _marker(30, "2.08"), _marker(70.25, "2.14"),
        _marker(110, "2.26", "2,20"), _marker(150, "2.26"),
        _marker(190, "2.32"), _marker(230, "2.38"),
    )
    fitted = fit_time_axis(markers, (2, 10))
    assert [choice.text for choice in fitted.selected] == ["2.08", "2.14", "2,20", "2.26", "2.32", "2.38"]
    assert fitted.calibration.seconds_per_pixel == pytest.approx(0.0015)
    assert fitted.residual_seconds[1] == pytest.approx(-0.000375)
    assert fitted.calibration.duration == pytest.approx(0.30)


def test_inconsistent_interior_ocr_is_reported_when_remaining_evidence_is_enough():
    markers = tuple(_marker(40 * i, text)
                    for i, text in enumerate(("3.00", "3.1", "9.7", "3.3", "3.4")))
    fitted = fit_time_axis(markers, (2, 10))
    assert fitted.selected[2] is None and fitted.residual_seconds[2] is None


@pytest.mark.parametrize(("positions", "texts", "message"), [
    ([0, 20, 40, 60], [("2.80",), ("2.61",), ("2.43",), ("2.10",)], "crescente e consistente"),
    ([0, 20, 40, 60, 80], [("2.00",), ("2.1",), ("2.2",), ("2.3",), ()], "extremidades"),
    ([0, 20, 40, 60, 80], [("2.00",), ("2.1",), ("2.2",), ("2.3",), ("2.49",)], "crescente e consistente"),
    ([0, 20, 45, 60], [("2.0",), ("2.1",), ("2.2",), ("2.3",)], "erro espacial"),
])
def test_rejects_inconsistent_axis_and_failure_to_read_endpoints(positions, texts, message):
    markers = tuple(_marker(x, *values) for x, values in zip(positions, texts, strict=True))
    with pytest.raises(ValueError, match=message):
        fit_time_axis(markers, (2, 10))


def test_resampling_validates_actual_grid_when_duration_rounds_down():
    times, values = resample_signal([0, 0.25], [4, 5], duration=0.58, sample_rate=4)
    np.testing.assert_array_equal(times, [0, 0.25])
    np.testing.assert_array_equal(values, [4, 5])
    with pytest.raises(ValueError, match="não comporta"):
        resample_signal([0, 1], [4, 5], duration=0.05, sample_rate=4)


def test_short_boundary_estimates_are_opt_in_marked_and_constant():
    cal = TimeCalibration(0, 4, 10, 5)
    x = np.arange(11)
    amplitude = np.r_[np.nan, np.arange(1, 9), np.nan, np.nan]
    with pytest.raises(ValueError, match="margem"):
        resample_calibrated_waveform(x, amplitude, cal, sample_rate=20)
    output = resample_calibrated_waveform(x, amplitude, cal, sample_rate=20, edge_hold_pixels=2)
    np.testing.assert_allclose(output.values, np.clip(10 * output.times, 1, 8))
    np.testing.assert_array_equal(output.boundary_held, (output.times < 0.1) | (output.times > 0.8))
    assert np.isnan(amplitude[[0, 9, 10]]).all()
    amplitude[5] = np.nan
    with pytest.raises(ValueError, match="lacuna interna"):
        resample_calibrated_waveform(x, amplitude, cal, sample_rate=20, edge_hold_pixels=2)


def test_calibrates_and_resamples_all_official_panels_from_their_raster():
    path = Path("data/raw/Figure1.png")
    if not path.exists():
        pytest.skip("Figure1.png oficial não está disponível neste clone.")
    official = np.asarray(Image.open(path).convert("RGB"))
    references = [(5.665, 6.165, 1), (1.345, 1.845, 3), (1.085, 1.585, 1)]
    panels = segment_graphs(official)
    assert [panel.signal for panel in panels] == ["normal", "still", "vsd"]
    for panel, (start, end, held) in zip(panels, references, strict=True):
        graph = preprocess_graph(panel)
        axis = calibrate_time_ruler(graph.ruler_image, graph.grid_mask, graph.plot_bbox, global_x0=panel.bbox[0])
        cal = axis.calibration
        assert (cal.t0, cal.t1, cal.duration) == pytest.approx((start, end, 0.5))
        readings = [float(reading.text.replace(",", ".")) for reading in axis.selected]
        np.testing.assert_allclose(readings, np.linspace(start, end, 11), atol=1e-10)
        assert max(abs(r) for r in axis.residual_seconds) < 0.001

        left, top, right, bottom = graph.plot_bbox
        mask = graph.trace_mask[top:bottom, left:right]
        waveform = extract_waveform(mask, int(mask.sum(axis=1).argmax()))
        pixels = waveform.x_local + graph.plot_global_bbox[0]
        result = resample_calibrated_waveform(pixels, waveform.amplitude_pixels, cal, edge_hold_pixels=2)
        assert result.times.size == 2500
        assert result.times[-1] == pytest.approx(0.4998)
        np.testing.assert_allclose(np.diff(result.times), 1 / 5000)
        assert result.values.dtype == np.float64 and np.isfinite(result.values).all()
        assert result.boundary_held.sum() == held
        assert result.values.min() >= np.nanmin(waveform.amplitude_pixels) - 1e-12
        assert result.values.max() <= np.nanmax(waveform.amplitude_pixels) + 1e-12
        # Oráculo pontual: combina as duas amplitudes raster vizinhas em x.
        i = np.arange(10, 2490, 113)
        native_x = cal.x0 + result.times[i] / cal.seconds_per_pixel - pixels[0]
        left_index = native_x.astype(int)
        weight = native_x - left_index
        expected = (1 - weight) * waveform.amplitude_pixels[left_index] + weight * waveform.amplitude_pixels[left_index + 1]
        np.testing.assert_allclose(result.values[i], expected, atol=1e-9)
