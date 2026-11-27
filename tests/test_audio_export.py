"""Verifica a exportação de áudio com oráculos manuais e séries locais."""

import numpy as np
import pytest

from src.audio_export import compute_shared_gain, quantize_pcm16, validate_audio_signal


@pytest.mark.parametrize("values,gain,expected", [
    ([0.9, 1.8, 2.2], 2.0, [2, 4, 4]),
    ([-0.9, -1.8, -2.2], 2.0, [-2, -4, -4]),
    ([-0.0, 0.0], 20.0, [0, 0]),
    ([-3.5, -2.5, -1.5, -0.5, 0.5, 1.5, 2.5, 3.5], 1.0,
     [-4, -2, -2, 0, 0, 2, 2, 4]),
    ([1.25] * 4, 8.0, [10] * 4),
])
def test_quantization_manual_values(values, gain, expected):
    codes, saturated = quantize_pcm16(np.array(values), gain)
    np.testing.assert_array_equal(codes, expected)
    assert codes.dtype == np.int16 and saturated == 0


def test_pcm_limits_count_only_codes_changed_by_clipping():
    values = np.array([-32769.0, -32768.5, -32768.0, 32767.0, 32767.49, 32767.5, 32768.0])
    codes, saturated = quantize_pcm16(values, 1)
    np.testing.assert_array_equal(codes, [-32768, -32768, -32768, 32767, 32767, 32767, 32767])
    assert saturated == 3


def test_pcm_saturates_finite_extremes_without_overflow():
    with np.errstate(over="raise", invalid="raise"):
        codes, saturated = quantize_pcm16(np.array([-1e308, 1e308]), 3.0)
    np.testing.assert_array_equal(codes, [-32768, 32767])
    assert saturated == 2


def test_shared_gain_preserves_raster_amplitudes_and_polarity_to_half_step():
    large = np.array([2.0, -4.0, 0.0])
    small = large / 2
    gain = compute_shared_gain(small, large)
    assert gain == pytest.approx(7782.1625)
    loud_pcm, _ = quantize_pcm16(large, gain)
    quiet_pcm, _ = quantize_pcm16(small, gain)
    np.testing.assert_array_equal(loud_pcm, [15564, -31129, 0])
    np.testing.assert_array_equal(quiet_pcm, [7782, -15564, 0])
    np.testing.assert_array_equal(np.sign(loud_pcm), np.sign(large))
    np.testing.assert_array_equal(np.sign(quiet_pcm), np.sign(small))
    assert abs(int(loud_pcm[1]) - 2 * int(quiet_pcm[1])) <= 1


def test_shared_gain_of_silent_signals_preserves_silence():
    silence = np.zeros(2500, dtype=np.float64)
    gain = compute_shared_gain(silence, silence, silence)
    assert gain == 1.0
    codes, n = quantize_pcm16(silence, gain)
    assert not codes.any() and n == 0


def test_synthetic_sine_is_reproducible_and_does_not_modify_input():
    time = np.arange(2500) / 5000
    signal = 8 * np.sin(2 * np.pi * 125 * time)
    original = signal.copy()
    signal.setflags(write=False)
    first, clipped = quantize_pcm16(signal, 100)
    second, _ = quantize_pcm16(signal, 100)
    np.testing.assert_array_equal(first, second)
    np.testing.assert_array_equal(signal, original)
    np.testing.assert_array_equal(first[[0, 10, 20, 30, 40]], [0, 800, 0, -800, 0])
    assert not clipped and np.max(np.abs(first / 100 - signal)) <= 0.005


@pytest.mark.parametrize("values", [[], [np.nan], [np.inf], [-np.inf], [[0.0]], 1.0])
def test_quantization_rejects_invalid_vectors(values):
    with pytest.raises(ValueError):
        quantize_pcm16(np.asarray(values), 1.0)


@pytest.mark.parametrize("values", [["0"], [0.0j], [True]])
def test_quantization_rejects_non_real_dtypes(values):
    with pytest.raises(TypeError, match="reais"):
        quantize_pcm16(np.asarray(values), 1.0)


@pytest.mark.parametrize("gain", [0, -1.0, np.inf, np.nan])
def test_quantization_rejects_invalid_gain(gain):
    with pytest.raises(ValueError, match="ganho"):
        quantize_pcm16(np.ones(2), gain)


@pytest.mark.parametrize("rate", [0, -5000, 44100, 5000.0, True])
def test_audio_signal_requires_an_integer_rate_of_5000(rate):
    with pytest.raises(ValueError, match="taxa"):
        validate_audio_signal(np.zeros(2500), rate, 0.5)


def test_audio_signal_rejects_wrong_length_duration_and_dtype():
    with pytest.raises(ValueError, match="2.500"):
        validate_audio_signal(np.zeros(2499), 5000, 0.5)
    with pytest.raises(ValueError, match="duração"):
        validate_audio_signal(np.zeros(2500), 5000, 0.4998)
    with pytest.raises(TypeError, match="float64"):
        validate_audio_signal(np.zeros(2500, np.float32), 5000, 0.5)
    assert validate_audio_signal(np.zeros(2500), 5000, 0.5).shape == (2500,)
