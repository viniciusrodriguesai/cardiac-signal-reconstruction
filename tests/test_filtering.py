"""Oráculos independentes para filtros espaciais do grupo."""

import math

import numpy as np
import pytest

from src import filtering
from src.correlation import correlate2d
from src.filtering import gaussian_filter, gaussian_kernel, sobel_filter
from src.preprocessing import preprocess_graph
from src.segmentation import segment_graphs
from tests.test_segmentation import official_image


SLIDE_SIGMA = 1 / math.sqrt(2 * math.log(2))
SLIDE_KERNEL = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]]) / 16
ATOL = 1e-14


def test_gaussian_kernel_matches_hand_calculated_weights():
    # Para este sigma, os pesos a distâncias quadradas 0, 1 e 2
    # são 1, 1/2 e 1/4 antes da divisão pela soma 4.
    kernel = gaussian_kernel(3, SLIDE_SIGMA)
    assert kernel.dtype == np.float64
    np.testing.assert_allclose(kernel, SLIDE_KERNEL, rtol=0, atol=ATOL)


@pytest.mark.parametrize("size,shape", [(1, (1, 1)), (5, (5, 5)), ((3, 7), (3, 7))])
def test_gaussian_kernel_is_symmetric_and_sums_to_one(size, shape):
    kernel = gaussian_kernel(size, np.float64(1.1))
    assert kernel.shape == shape
    np.testing.assert_array_equal(kernel, kernel[::-1, :])
    np.testing.assert_array_equal(kernel, kernel[:, ::-1])
    assert (kernel > 0).all()
    assert kernel.sum() == pytest.approx(1, rel=0, abs=ATOL)
    assert kernel[shape[0] // 2, shape[1] // 2] == kernel.max()


@pytest.mark.parametrize("sigma", [0, -1, np.nan, np.inf, -np.inf, 10 ** 400])
def test_gaussian_rejects_invalid_sigma_values(sigma):
    with pytest.raises(ValueError, match="Sigma"):
        gaussian_kernel(3, sigma)


@pytest.mark.parametrize("sigma", [True, np.bool_(False), "1", 1j, None])
def test_gaussian_rejects_nonreal_sigma(sigma):
    with pytest.raises(TypeError, match="Sigma"):
        gaussian_kernel(3, sigma)


@pytest.mark.parametrize("size", [0, -3, 2, (3, 4), (0, 3), (3,), (3, 3, 3)])
def test_gaussian_rejects_invalid_dimensions(size):
    with pytest.raises(ValueError):
        gaussian_kernel(size, 1)


@pytest.mark.parametrize("size", [False, np.bool_(True), 3.0, (3, 5.5), [3, 3]])
def test_gaussian_rejects_noninteger_sizes(size):
    with pytest.raises(TypeError):
        gaussian_kernel(size, 1)


def test_gaussian_tiny_sigma_converges_to_a_central_impulse():
    expected = np.zeros((3, 3))
    expected[1, 1] = 1
    np.testing.assert_array_equal(gaussian_kernel(np.int64(3), 5e-324), expected)


def test_gaussian_huge_sigma_converges_to_uniform_weights():
    np.testing.assert_array_equal(gaussian_kernel(3, 1e308), np.full((3, 3), 1 / 9))


def test_gaussian_impulse_has_the_expected_aligned_response():
    impulse = np.zeros((5, 7), dtype=np.bool_)
    impulse[2, 3] = True
    expected = np.zeros((5, 7))
    expected[1:4, 2:5] = SLIDE_KERNEL
    output = gaussian_filter(impulse, 3, SLIDE_SIGMA)
    assert output.dtype == np.float64
    np.testing.assert_allclose(output, expected, rtol=0, atol=ATOL)


def test_gaussian_constant_including_all_borders_and_corners():
    # Com nível 16, os numeradores da máscara são os pesos efetivos.
    expected = [[9, 12, 12, 9], [12, 16, 16, 12], [9, 12, 12, 9]]
    actual = gaussian_filter(np.full((3, 4), 16), 3, SLIDE_SIGMA)
    np.testing.assert_allclose(actual, expected, rtol=0, atol=ATOL)


def test_gaussian_preserves_a_linear_ramp_in_the_interior():
    y, x = np.indices((7, 9))
    image = 2 * x - 3 * y + 5
    actual = gaussian_filter(image, (3, 5), 0.8)
    assert actual.shape == image.shape
    np.testing.assert_allclose(actual[1:-1, 2:-2], image[1:-1, 2:-2], rtol=0, atol=ATOL)


@pytest.mark.parametrize("direction", [1, -1], ids=["rise", "fall"])
@pytest.mark.parametrize("axis", ["x", "y"], ids=["vertical-edge", "horizontal-edge"])
def test_sobel_step_resolves_edge_axis_and_sign(axis, direction):
    image = np.zeros((7, 9), dtype=np.uint8)
    image[:, 4:] = 1
    if axis == "y":
        image = image.T
    if direction < 0:
        image = 1 - image

    result = sobel_filter(image)
    expected = np.zeros((5, 7))
    expected[:, 2:4] = 4 * direction
    if axis == "y":
        expected = expected.T
    active, inactive = (result.gx, result.gy) if axis == "x" else (result.gy, result.gx)
    interior = np.s_[1:-1, 1:-1]
    np.testing.assert_array_equal(active[interior], expected)
    np.testing.assert_array_equal(inactive[interior], np.zeros_like(expected))
    np.testing.assert_array_equal(result.magnitude[interior], abs(expected))


def test_sobel_ramp_magnitude_and_orientation():
    y, x = np.indices((6, 9))
    image = 3 * x - 4 * y
    result = sobel_filter(image)
    expected = (24, -32, 40, -math.atan(4 / 3))
    for values, value in zip(
        (result.gx, result.gy, result.magnitude, result.orientation), expected, strict=True
    ):
        assert values.shape == image.shape and values.dtype == np.float64
        np.testing.assert_allclose(values[1:-1, 1:-1], value, rtol=0, atol=ATOL)


def test_sobel_diagonal_window_from_lecture_uses_euclidean_norm():
    image = [[10, 10, 10], [0, 10, 10], [0, 0, 10]]
    result = sobel_filter(image)
    assert result.gx[1, 1] == 30
    assert result.gy[1, 1] == -30
    assert result.magnitude[1, 1] == pytest.approx(30 * math.sqrt(2))
    assert result.orientation[1, 1] == pytest.approx(-math.pi / 4)


def test_sobel_constant_field_including_all_borders_and_corners():
    # Em um canto somente três unidades de peso recebem intensidade 2.
    result = sobel_filter(np.full((3, 4), 2))
    gx = [[6, 0, 0, -6], [8, 0, 0, -8], [6, 0, 0, -6]]
    gy = [[6, 8, 8, 6], [0, 0, 0, 0], [-6, -8, -8, -6]]
    np.testing.assert_array_equal(result.gx, gx)
    np.testing.assert_array_equal(result.gy, gy)
    assert result.magnitude[0, 0] == pytest.approx(6 * math.sqrt(2))
    np.testing.assert_array_equal(result.magnitude[1, 1:-1], [0, 0])
    assert np.isnan(result.orientation[1, 1:-1]).all()


def test_all_spatial_responses_delegate_to_custom_correlation(monkeypatch):
    assert filtering.correlate2d is correlate2d
    calls = []
    responses = iter([np.array([[0.75]]), np.array([[3.0]]), np.array([[4.0]])])

    def spy(image, kernel):
        calls.append((image, np.asarray(kernel)))
        return next(responses)

    image = np.ones((1, 1), dtype=bool)
    monkeypatch.setattr(filtering, "correlate2d", spy)
    gaussian = gaussian_filter(image, 3, SLIDE_SIGMA)
    gradient = sobel_filter(image)
    assert len(calls) == 3
    for (received, weights), expected in zip(
        calls,
        [SLIDE_KERNEL, [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]],
         [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]],
        strict=True,
    ):
        assert received is image
        np.testing.assert_allclose(weights, expected, rtol=0, atol=ATOL)
    assert (gaussian.item(), gradient.gx.item(), gradient.gy.item()) == (0.75, 3, 4)
    assert gradient.magnitude.item() == 5


def test_filters_preserve_inputs_and_repeat_exactly():
    image = np.array([[0, 2, 3], [-4, 1, 3]], dtype=np.int16)
    original = image.copy()
    image.flags.writeable = False
    kernel = gaussian_kernel(3, 0.55)
    kernel.fill(0)
    assert gaussian_kernel(3, 0.55).sum() == pytest.approx(1)
    first = gaussian_filter(image, 5, 1.1)
    second = gaussian_filter(image, 5, 1.1)
    np.testing.assert_array_equal(first, second)
    assert first.shape == image.shape and not np.shares_memory(first, image)
    gradient = sobel_filter(image)
    repeated = sobel_filter(image)
    for name in ("gx", "gy", "magnitude", "orientation"):
        values = getattr(gradient, name)
        np.testing.assert_array_equal(values, getattr(repeated, name))
        assert values.shape == image.shape and not np.shares_memory(values, image)
    np.testing.assert_array_equal(image, original)


def test_light_smoothing_keeps_a_known_thin_waveform_and_attenuates_a_speck():
    trace = np.zeros((14, 24), dtype=bool)
    trace[6, 2:8] = True
    trace[3:7, 8] = True
    trace[4:10, 9] = True
    trace[6:9, 10] = True
    trace[6, 11:22] = True
    noisy = trace.copy()
    noisy[11, 16] = True
    output = gaussian_filter(noisy, 3, 0.55)

    np.testing.assert_array_equal(output >= 0.5, noisy)
    assert 0.5 < output[11, 16] < output[6, 16] < 1
    assert output[3, 8] >= 0.5 and output[9, 9] >= 0.5
    gradient = sobel_filter(trace)
    # Um trecho reto produz duas bordas assinadas e gradiente zero no centro.
    np.testing.assert_array_equal(gradient.gy[5:8, 16], [4, 0, -4])
    np.testing.assert_array_equal(gradient.magnitude[5:8, 16], [4, 0, 4])


def test_broader_smoothing_can_bridge_a_known_gap_between_thin_bands():
    bands = np.zeros((9, 13), dtype=bool)
    bands[2:4, 2:11] = True
    bands[5:7, 2:11] = True
    low = gaussian_filter(bands, 3, 0.55)
    high = gaussian_filter(bands, 5, 1.1)
    np.testing.assert_array_equal(low >= 0.5, bands)
    assert (high[4, 4:9] >= 0.5).all()
    assert (high[3:6, 4:9] >= 0.5).all()


@pytest.mark.parametrize(
    "signal,points",
    [
        ("normal", [(56, 114), (533, 10), (541, 179)]),
        ("still", [(54, 107), (296, 99), (304, 126), (541, 162)]),
        ("vsd", [(50, 106), (345, 17), (348, 192), (402, 54), (422, 131)]),
    ],
)
def test_filtering_the_three_official_graphs(official_image, signal, points):
    roi = next(region for region in segment_graphs(official_image) if region.signal == signal)
    graph = preprocess_graph(roi)
    trace = graph.trace_mask
    original = trace.copy()
    ruler = graph.ruler_image
    trace.flags.writeable = False

    smoothed = gaussian_filter(trace, 3, 0.55)
    gradient = sobel_filter(trace)
    combined = sobel_filter(smoothed)
    np.testing.assert_array_equal(trace, original)
    np.testing.assert_array_equal(smoothed >= 0.5, original)
    np.testing.assert_array_equal(graph.ruler_image, ruler)
    for result in (gradient, combined):
        for values in (result.gx, result.gy, result.magnitude, result.orientation):
            assert values.shape == original.shape and values.dtype == np.float64
        assert np.isfinite(result.magnitude).all() and result.magnitude.max() > 0

    q = math.exp(-1 / (2 * 0.55 ** 2))
    for x, y in points:
        assert original[y, x]
        a, b, c, d, e, f, g, h, i = map(
            int, original[y - 1:y + 2, x - 1:x + 2].flat
        )
        expected = (e + q * (b + d + f + h) + q ** 2 * (a + c + g + i)) / (1 + 2 * q) ** 2
        gx = c + 2 * f + i - a - 2 * d - g
        gy = g + 2 * h + i - a - 2 * b - c
        assert smoothed[y, x] == pytest.approx(expected, abs=ATOL, rel=0)
        assert gradient.gx[y, x] == gx and gradient.gy[y, x] == gy
        assert gradient.magnitude[y, x] == pytest.approx(math.sqrt(gx**2 + gy**2))
