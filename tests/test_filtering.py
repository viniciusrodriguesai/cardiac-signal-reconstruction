"""Oráculos independentes para filtros espaciais do grupo."""

import math

import numpy as np
import pytest

from src.filtering import gaussian_filter, gaussian_kernel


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
