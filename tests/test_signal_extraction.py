"""Oráculos sintéticos independentes para extração de sinais rasterizados."""

import numpy as np
import pytest
from PIL import Image

from src import signal_extraction
from src.preprocessing import preprocess_graph
from src.signal_extraction import (
    TimeCalibration,
    extract_waveform,
    interpolate_missing_samples,
    map_pixels_to_amplitude,
    resample_signal,
)
from src.segmentation import segment_graphs


def test_calibration_maps_global_pixels_using_two_arbitrary_markers():
    calibration = TimeCalibration(x0=17, t0=2.3, x1=117, t1=2.8)
    assert calibration.seconds_per_pixel == pytest.approx(0.005)
    assert calibration.time_at(67) == pytest.approx(2.55)
    assert calibration.time_at(np.array([17, 117])).tolist() == pytest.approx([2.3, 2.8])


def test_calibration_rejects_degenerate_or_nonincreasing_markers():
    with pytest.raises(ValueError):
        TimeCalibration(1, 2, 1, 3)
    with pytest.raises(ValueError):
        TimeCalibration(1, 3, 2, 2)


def test_vertical_mapping_inverts_image_axis_without_normalizing():
    result = map_pixels_to_amplitude(np.array([12, 10, 8]), baseline_y=10, scale=0.5)
    assert result.tolist() == [pytest.approx(-1), 0, pytest.approx(1)]


def test_extracts_thick_constant_trace_and_preserves_input():
    mask = np.zeros((15, 40), dtype=bool)
    mask[6:9, :] = True
    original = mask.copy()
    result = extract_waveform(mask, baseline_y=7, global_y0=100)
    np.testing.assert_allclose(result.y_local, 7)
    np.testing.assert_allclose(result.y_global, 107)
    np.testing.assert_allclose(result.amplitude_pixels, 0)
    assert result.observed.all()
    assert not result.interpolated.any()
    np.testing.assert_array_equal(mask, original)


def test_tracks_ramp_and_marks_multiple_separated_candidates_ambiguous():
    mask = np.zeros((30, 40), dtype=bool)
    for x in range(40):
        y = 5 + x // 4
        mask[y:y + 3, x] = True
        if x in (17, 18, 19):
            mask[22:24, x] = True
    result = extract_waveform(mask, baseline_y=15, max_step=3)
    np.testing.assert_allclose(result.y_local, 6 + np.arange(40) // 4)
    assert result.ambiguous[17:20].all()
    assert result.candidate_min_y[17] < result.candidate_max_y[17]


def test_preserves_synthetic_sinusoid_extrema_at_raster_resolution():
    width = 120
    x = np.arange(width)
    center = np.rint(20 + 8 * np.sin(2 * np.pi * x / 30)).astype(int)
    mask = np.zeros((40, width), dtype=bool)
    mask[center, x] = True
    result = extract_waveform(mask, baseline_y=20, max_step=4)
    # O oráculo usa a função seno e o arredondamento do raster, sem chamar o rastreador.
    expected_amplitude = 20 - center
    assert np.mean(np.abs(result.amplitude_pixels - expected_amplitude)) == pytest.approx(0)
    assert np.max(result.amplitude_pixels) == pytest.approx(8)
    assert np.min(result.amplitude_pixels) == pytest.approx(-8)


def test_interpolates_only_short_internal_gaps_and_preserves_end_gaps():
    values = np.array([np.nan, 0., np.nan, np.nan, 6., np.nan, np.nan, np.nan, 12., np.nan])
    result, estimated = interpolate_missing_samples(values, max_gap=2)
    assert np.isnan(result[0]) and np.isnan(result[-1])
    np.testing.assert_allclose(result[2:4], [2, 4])
    assert estimated.tolist() == [False, False, True, True, False, False, False, False, False, False]
    assert np.isnan(result[5:8]).all()
    np.testing.assert_array_equal(np.isnan(values), [True, False, True, True, False, True, True, True, False, True])


def test_tracks_once_and_keeps_interpolated_column_separate(monkeypatch):
    mask = np.zeros((5, 3), dtype=bool)
    mask[1, 0] = True
    mask[3, 2] = True
    track = signal_extraction._track_candidates
    calls = []

    def count_tracking(candidates, step):
        calls.append(candidates)
        return track(candidates, step)

    monkeypatch.setattr(signal_extraction, "_track_candidates", count_tracking)
    trace = extract_waveform(mask, 2)
    assert len(calls) == 1
    np.testing.assert_array_equal(trace.y_local, [1, 2, 3])
    np.testing.assert_array_equal(trace.observed, [True, False, True])
    np.testing.assert_array_equal(trace.interpolated, [False, True, False])


def test_resamples_half_second_to_2500_finite_float_samples():
    times = np.linspace(0, 0.5, 501)
    values = 2 * times + 1
    target, result = resample_signal(times, values, duration=0.5)
    assert target.size == 2500
    assert target[1] - target[0] == pytest.approx(0.0002)
    assert target[-1] == pytest.approx(0.4998)
    assert target.size / 5000 == pytest.approx(0.5)
    np.testing.assert_allclose(result, 2 * target + 1)
    assert result.dtype == np.float64 and np.isfinite(result).all()


def test_rejects_uncovered_nonmonotonic_and_nonfinite_series():
    with pytest.raises(ValueError):
        resample_signal([0.1, 0.5], [1, 2], 0.5)
    with pytest.raises(ValueError):
        resample_signal([0, 0.2, 0.1], [1, 2, 3], 0.2)
    with pytest.raises(ValueError):
        resample_signal([0, 0.5], [1, np.nan], 0.5)


def test_extracts_trace_from_each_official_panel_when_local_material_exists():
    from pathlib import Path

    path = Path("data/raw/Figure1.png")
    if not path.exists():
        pytest.skip("Figure1.png oficial não está disponível neste clone.")
    image = np.asarray(Image.open(path).convert("RGB"))
    panels = segment_graphs(image)
    assert tuple(panel.signal for panel in panels) == ("normal", "still", "vsd")
    for panel in panels:
        clean = preprocess_graph(panel)
        x0, y0, x1, y1 = clean.plot_bbox
        mask = clean.trace_mask[y0:y1, x0:x1]
        counts = mask.sum(axis=0)
        assert np.count_nonzero(counts) > 0.95 * mask.shape[1]
        baseline = int(np.argmax(mask.sum(axis=1)))
        extracted = extract_waveform(mask, baseline_y=baseline)
        assert extracted.observed.sum() > 0.95 * mask.shape[1]
        np.testing.assert_array_equal(extracted.ambiguous, extracted.candidate_count > 1)
        assert extracted.candidate_count.max() >= 2

