"""Verifica a exportação de áudio com oráculos manuais e séries locais."""

from pathlib import Path
import struct
import wave

import numpy as np
import pytest

from src.audio_export import (
    compute_quantization_metrics, compute_shared_gain, export_wav, load_calibrated_audio, quantize_pcm16,
    reconstruct_audio, validate_audio_signal, validate_wav,
)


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


def test_duration_tolerates_float_roundoff_but_rejects_one_frame_error():
    samples = np.zeros(2500)
    assert validate_audio_signal(samples, 5000, np.nextafter(0.5, 1)) is samples
    with pytest.raises(ValueError, match="duração calibrada"):
        validate_audio_signal(samples, 5000, 0.5 + 1 / 5000)


def test_wav_header_mono_pcm16_little_endian_and_exact_round_trip(tmp_path):
    codes = np.zeros(2500, dtype=">i2")
    codes[:6] = [-32768, -256, -1, 0, 258, 32767]
    first, second = tmp_path / "first.wav", tmp_path / "second.wav"
    export_wav(first, codes)
    export_wav(second, codes)
    actual = first.read_bytes()
    assert actual == second.read_bytes()
    assert len(actual) == 5044
    assert actual[:4] == b"RIFF" and actual[8:16] == b"WAVEfmt "
    assert struct.unpack_from("<I", actual, 4) == (5036,)
    assert struct.unpack_from("<IHHIIHH", actual, 16) == (16, 1, 1, 5000, 10000, 2, 16)
    assert actual[36:44] == b"data\x88\x13\x00\x00"
    assert actual[44:56] == bytes.fromhex("00 80 00 ff ff ff 00 00 02 01 ff 7f")
    assert actual[56:] == bytes(4988)
    decoded, header = validate_wav(first, codes)
    np.testing.assert_array_equal(decoded, codes)
    assert (header["frame_count"], header["duration_seconds"], header["compression"]) == (2500, 0.5, "NONE")
    with wave.open(str(first), "rb") as reader:
        assert reader.getparams()[:5] == (1, 2, 5000, 2500, "NONE")
        assert len(reader.readframes(2501)) == 5000
    assert codes.dtype == np.dtype(">i2")


@pytest.mark.parametrize("offset", [0, 4, 20, 22, 24, 28, 32, 34, 40, 44])
def test_wav_validation_rejects_header_or_payload_corruption(tmp_path, offset):
    path = tmp_path / "audio.wav"
    codes = np.zeros(2500, dtype=np.int16)
    export_wav(path, codes)
    raw = bytearray(path.read_bytes())
    raw[offset] ^= 1
    path.write_bytes(raw)
    with pytest.raises(ValueError, match="cabeçalho|amostras"):
        validate_wav(path, codes)


@pytest.mark.parametrize("change", [-1, 1])
def test_wav_validation_rejects_wrong_file_length(tmp_path, change):
    path = tmp_path / "audio.wav"
    codes = np.zeros(2500, dtype=np.int16)
    export_wav(path, codes)
    raw = path.read_bytes()
    path.write_bytes(raw[:-1] if change < 0 else raw + b"\x00")
    with pytest.raises(ValueError, match="tamanho"):
        validate_wav(path, codes)


@pytest.mark.parametrize("codes", [
    np.zeros(2500, dtype=np.uint16), np.zeros((2500, 1), dtype=np.int16),
    np.zeros(2499, dtype=np.int16), np.zeros(2500, dtype=np.int32),
])
def test_wav_export_rejects_invalid_codes_before_touching_target(tmp_path, codes):
    path = tmp_path / "audio.wav"
    path.write_bytes(b"conteudo anterior")
    with pytest.raises(ValueError, match="2.500"):
        export_wav(path, codes)
    assert path.read_bytes() == b"conteudo anterior"


def test_quantization_metrics_match_manual_errors_and_power():
    metrics = compute_quantization_metrics(np.array([-2, 0, 2, 4]), np.array([-1, 0, 2, 3]))
    assert metrics["mae"] == 0.5 and metrics["mse"] == 0.5
    assert metrics["rmse"] == pytest.approx(0.7071067811865476)
    assert metrics["max_abs_error"] == 1
    assert metrics["sqnr_db"] == pytest.approx(10.79181246047625)
    assert metrics["before"] == pytest.approx(
        {"min": -2, "max": 4, "mean": 1, "std": 2.2360679775, "rms": 2.4494897428}
    )
    assert metrics["after"] == pytest.approx(
        {"min": -1, "max": 3, "mean": 1, "std": 1.5811388301, "rms": 1.8708286934}
    )


@pytest.mark.parametrize("values", [np.zeros(4), np.ones(4)])
def test_sqnr_is_absent_when_exact_conversion_has_no_error(values):
    metrics = compute_quantization_metrics(values, values.copy())
    assert metrics["rmse"] == 0 and metrics["sqnr_db"] is None


@pytest.mark.parametrize("field", [
    "identity", "relative_grid", "absolute_grid", "duration", "boundary", "frame_count",
])
def test_npz_loading_rejects_inconsistent_calibration(tmp_path, field):
    panel = tmp_path / "normal"
    panel.mkdir()
    path = panel / "resampled_5000hz.npz"
    times = np.linspace(0, 0.5, 2500, endpoint=False)
    archive = {
        "amplitude_pixels": np.zeros(2500), "time_relative_seconds": times.copy(),
        "time_absolute_seconds": times + 3.0, "boundary_held": np.zeros(2500, dtype=bool),
        "sample_rate_hz": 5000, "duration_seconds": 0.5,
    }
    metadata = {
        "signal": "normal", "axis": {"t0": 3.0, "t1": 3.5}, "sample_rate_hz": 5000,
        "sample_count": 2500, "duration_seconds": 0.5, "last_sample_seconds_relative": 0.4998,
        "boundary_hold_sample_indices": [],
    }
    np.savez(path, **archive)
    assert load_calibrated_audio(path, metadata).values.size == 2500
    if field == "identity":
        metadata["signal"] = "still"
    if field == "relative_grid":
        archive["time_relative_seconds"][1] = 0.0
    if field == "absolute_grid":
        archive["time_absolute_seconds"] += 0.01
    if field == "duration":
        metadata["axis"]["t1"] = 3.6
    if field == "boundary":
        archive["boundary_held"][-1] = True
    if field == "frame_count":
        metadata["sample_count"] = 2499
    np.savez(path, **archive)
    with pytest.raises(ValueError, match="calibração"):
        load_calibrated_audio(path, metadata)


def test_exports_all_official_signals_to_exact_independently_quantized_wavs(tmp_path):
    names = ("normal", "still", "vsd")
    waveforms = tuple(Path("waveforms") / name / "resampled_5000hz.npz" for name in names)
    calibration = Path("intermediate/time_calibration/time_calibration_metadata.json")
    local_root = Path("outputs")
    source_files = (*waveforms, calibration)
    if not all((local_root / relative).is_file() for relative in source_files):
        pytest.skip("Os NPZ oficiais e a calibração da Etapa 7 são artefatos locais.")
    snapshots = {relative: (local_root / relative).read_bytes() for relative in source_files}
    for relative, content in snapshots.items():
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
    amplitudes = {}
    for name, relative in zip(names, waveforms, strict=True):
        with np.load(tmp_path / relative, allow_pickle=False) as source:
            amplitudes[name] = source["amplitude_pixels"]
    # Oráculo escalar em Python: arredondamento e empacotamento fora do NumPy.
    peak = max(abs(float(value)) for signal in amplitudes.values() for value in signal)
    expected_gain = 31128.65 / peak
    report = reconstruct_audio(tmp_path)
    assert report["gain_codes_per_pixel"] == pytest.approx(expected_gain)
    assert sorted(p.name for p in (tmp_path / "audio").glob("*.wav")) == [f"{n}.wav" for n in names]
    payloads = set()
    for name, record in zip(names, report["results"], strict=True):
        path = tmp_path / "audio" / f"{name}.wav"
        codes = [round(float(sample) * expected_gain) for sample in amplitudes[name]]
        expected_bytes = struct.pack("<2500h", *codes)
        with wave.open(str(path), "rb") as reader:
            assert reader.getparams()[:5] == (1, 2, 5000, 2500, "NONE")
            assert reader.readframes(2500) == expected_bytes
            assert not reader.readframes(1)
        payloads.add(path.read_bytes())
        assert path.stat().st_size == 5044
        assert record["signal"] == name and record["saturated_samples"] == 0
        assert record["metrics_px"]["max_abs_error"] <= 0.5 / expected_gain + 1e-12
        with np.load(tmp_path / "intermediate/audio_export" / name / "samples.npz") as evidence:
            np.testing.assert_array_equal(evidence["before_pcm_px"], amplitudes[name])
            np.testing.assert_array_equal(evidence["quantized_pcm16"], codes)
            np.testing.assert_array_equal(evidence["decoded_pcm16"], codes)
    assert len(payloads) == 3
    assert all((tmp_path / path).read_bytes() == data for path, data in snapshots.items())
    assert all((local_root / path).read_bytes() == data for path, data in snapshots.items())
