"""Verifica o fluxo completo e a preservação das saídas em caso de falha."""

import hashlib
from pathlib import Path
import struct
from types import SimpleNamespace
import wave

import numpy as np
from PIL import Image
import pytest

from src import filtering, pipeline


FIGURE = Path(__file__).resolve().parents[1] / "data/raw/Figure1.png"
SIGNALS = ("normal", "still", "vsd")
# Leitura independente da régua e das ROIs da imagem oficial.
STARTS = (5.665, 1.345, 1.085)
BOXES = ((10, 5, 701, 248), (10, 276, 701, 504), (9, 531, 700, 759))
PNG_SHA256 = "46fe30af0540d037fb0fb5266dce99c4dcdab4a5a9a74762a247bde34b82439b"


@pytest.fixture(scope="module")
def first_reconstruction(tmp_path_factory):
    if not FIGURE.is_file():
        pytest.skip("Figure1.png oficial indisponível")
    tmp_path = tmp_path_factory.mktemp("first-reconstruction")
    source = tmp_path / "source.png"
    source.write_bytes(FIGURE.read_bytes())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == PNG_SHA256
    with Image.open(source) as image:
        original = np.asarray(image)

    calls = []
    correlate = filtering.correlate2d

    def record_correlation(image, kernel):
        calls.append((image.shape, np.asarray(kernel)))
        return correlate(image, kernel)

    clean = tmp_path / "clean"
    clean.mkdir()
    assert not list(clean.iterdir())
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(filtering, "correlate2d", record_correlation)
        outcome = pipeline.run_pipeline(source, clean)
    return clean, outcome, source, original, calls


def test_full_reconstruction_from_official_figure(first_reconstruction):
    clean, outcome, source, original, calls = first_reconstruction
    png = clean / pipeline.EVIDENCE_DIR / "original.png"
    assert png.read_bytes() == source.read_bytes()
    assert tuple(result["signal"] for result in outcome["results"]) == SIGNALS
    assert tuple(tuple(result["roi_bbox"]) for result in outcome["results"]) == BOXES
    assert len(calls) == 9
    assert hashlib.sha256(source.read_bytes()).hexdigest() == PNG_SHA256

    uu = np.arange(-1, 2, dtype=np.float64)**2
    weights = np.exp(-(uu[:, None] + uu[None, :]) / (2 * 0.55**2))
    weights /= weights.sum()
    audio_bytes = []
    before_pcm = []
    decoded = []
    for i, result in enumerate(outcome["results"]):
        name = result["signal"]
        x0, y0, x1, y1 = BOXES[i]
        shapes_and_masks = calls[3 * i:3 * i + 3]
        assert all(shape == (y1 - y0, x1 - x0) for shape, _ in shapes_and_masks)
        np.testing.assert_allclose(shapes_and_masks[0][1], weights, rtol=0, atol=1e-16)
        np.testing.assert_array_equal(shapes_and_masks[1][1], [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
        np.testing.assert_array_equal(shapes_and_masks[2][1], [[-1, -2, -1], [0, 0, 0], [1, 2, 1]])
        actual = [float(m["selected"]["text"].replace(",", ".")) for m in result["ocr_markers"]]
        np.testing.assert_allclose(actual, STARTS[i] + 0.05 * np.arange(11), atol=1e-12, rtol=0)
        assert result["max_abs_residual_seconds"] < 0.00075
        assert result["saturated_samples"] == 0
        assert result["distance_to_mask_max_px"] <= 0.5

        evidence = png.parent / name
        with Image.open(evidence / "roi.png") as roi:
            np.testing.assert_array_equal(np.asarray(roi), original[y0:y1, x0:x1])
        with np.load(evidence / "raster.npz") as raster:
            np.testing.assert_array_equal(raster["gaussian"] >= 0.5, raster["trace_mask"])
            assert not np.any(raster["trace_mask"] & raster["removed_mask"])
            np.testing.assert_allclose(raster["sobel_magnitude"],
                                       np.hypot(raster["sobel_gx"], raster["sobel_gy"]))

        wav_path = clean / "audio" / f"{name}.wav"
        raw = wav_path.read_bytes()
        audio_bytes.append(raw)
        with wave.open(str(wav_path), "rb") as wav:
            assert wav.getparams()[:5] == (1, 2, 5000, 2500, "NONE")
            pcm = np.frombuffer(wav.readframes(2500), dtype="<i2")
        assert len(raw) == 5044
        assert struct.unpack_from("<HHIIHH", raw, 20) == (1, 1, 5000, 10000, 2, 16)
        assert pcm.min() < 0 < pcm.max()
        decoded.append(pcm)
        with np.load(evidence / "resampled_5000hz.npz") as sampled:
            np.testing.assert_array_equal(sampled["time_relative_seconds"], np.arange(2500) / 5000)
            assert sampled["duration_seconds"] == pytest.approx(0.5, abs=1e-12)
            before_pcm.append(sampled["amplitude_pixels"])
        with np.load(evidence / "pcm.npz") as saved_pcm:
            np.testing.assert_array_equal(pcm, saved_pcm["quantized_pcm16"])
            np.testing.assert_array_equal(pcm, saved_pcm["decoded_pcm16"])

    independent_gain = (0.95 * 32767) / np.max(np.abs(before_pcm))
    for pcm, amplitudes in zip(decoded, before_pcm, strict=True):
        np.testing.assert_array_equal(pcm, np.rint(amplitudes * independent_gain))
        assert np.max(np.abs(pcm / independent_gain - amplitudes)) <= 0.5 / independent_gain
    assert len(set(audio_bytes)) == 3
    for figure in ("detected_rois.png", "processing_overview.png", "masks_and_filters.png",
                   "time_calibration.png"):
        with Image.open(png.parent / figure) as image:
            image.verify()


def test_reconstruction_ignores_stale_artifacts_and_repeats(tmp_path, first_reconstruction):
    first, results_a, source, _, _ = first_reconstruction
    second = tmp_path / "second"
    old_npz = second / "waveforms/normal/resampled_5000hz.npz"
    old_json = second / "intermediate/time_calibration/time_calibration_metadata.json"
    stale_audio = second / "audio/normal.wav"
    for artifact in (old_npz, old_json, stale_audio):
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_bytes(b"obsolete")

    results_b = pipeline.run_pipeline(source, second)
    assert results_a["results"] == results_b["results"]
    assert old_npz.read_bytes() == old_json.read_bytes() == b"obsolete"
    for name in SIGNALS:
        wav = Path("audio") / f"{name}.wav"
        assert (first / wav).read_bytes() == (second / wav).read_bytes()
        for file in ("trajectory.npz", "raster.npz", "resampled_5000hz.npz", "pcm.npz"):
            artifact = pipeline.EVIDENCE_DIR / name / file
            with np.load(first / artifact) as a, np.load(second / artifact) as b:
                assert a.files == b.files
                for key in a.files:
                    np.testing.assert_array_equal(a[key], b[key])


@pytest.mark.parametrize("kind,stage", [
    ("missing", "Leitura e validação"),
    ("corrupt", "Leitura e validação"),
    ("jpeg", "PNG estática"),
    ("blank", "Segmentação automática"),
    ("managed_path", "caminho gerado"),
])
def test_invalid_inputs_leave_existing_outputs_intact(tmp_path, kind, stage):
    output = tmp_path / "output"
    old = output / "audio/normal.wav"
    old.parent.mkdir(parents=True)
    old.write_bytes(b"previous WAV")
    source = tmp_path / "source.png"
    if kind == "corrupt":
        source.write_bytes(b"invalid PNG")
    elif kind == "jpeg":
        Image.new("RGB", (50, 40), "white").save(source, format="JPEG")
    elif kind == "blank":
        Image.new("RGB", (50, 40), "white").save(source)
    elif kind == "managed_path":
        source = old
    with pytest.raises(pipeline.PipelineError, match=stage):
        pipeline.run_pipeline(source, output)
    assert old.read_bytes() == b"previous WAV"
    assert list(output.iterdir()) == [output / "audio"]


def test_blank_time_ruler_fails_without_reusing_previous_calibration(tmp_path, monkeypatch):
    source = tmp_path / "source.png"
    Image.new("RGB", (101, 50), "white").save(source)
    output = tmp_path / "output"
    old = output / "intermediate/time_calibration/time_calibration_metadata.json"
    old.parent.mkdir(parents=True)
    old.write_bytes(b'{"duration_seconds":0.5}')
    roi = SimpleNamespace(signal="normal", bbox=(0, 0, 101, 50))
    grid = np.zeros((30, 101), dtype=bool)
    grid[:, 20:81:20] = True
    trace = np.zeros_like(grid)
    trace[14, :] = True
    graph = SimpleNamespace(
        grid_mask=grid, trace_mask=trace, plot_bbox=(0, 0, 101, 30),
        ruler_image=np.full((20, 101, 3), 255, dtype=np.uint8),
    )
    monkeypatch.setattr(pipeline, "segment_graphs", lambda image: (roi,))
    monkeypatch.setattr(pipeline, "preprocess_graph", lambda region: graph)
    with pytest.raises(pipeline.PipelineError, match="calibração temporal.*faixa de texto"):
        pipeline.run_pipeline(source, output)
    assert old.read_bytes() == b'{"duration_seconds":0.5}'
    assert not (output / "audio").exists()
    assert not list(output.glob(".reconstruction-*"))


def test_failed_publication_restores_previous_delivery(tmp_path, monkeypatch):
    root, staging = tmp_path / "final", tmp_path / "working"
    for directory, content in ((root, b"old"), (staging, b"new")):
        (directory / "audio").mkdir(parents=True)
        for name in SIGNALS:
            (directory / "audio" / f"{name}.wav").write_bytes(content)
        evidence = directory / pipeline.EVIDENCE_DIR
        evidence.mkdir(parents=True)
        (evidence / "metadata.json").write_bytes(content)
    replace = Path.replace

    def reject_second_new_file(self, target):
        if self == staging / "audio/still.wav":
            raise PermissionError("simulated failure")
        return replace(self, target)

    monkeypatch.setattr(Path, "replace", reject_second_new_file)
    with pytest.raises(PermissionError, match="simulated failure"):
        pipeline._publish(staging, root)
    for name in SIGNALS:
        assert (root / "audio" / f"{name}.wav").read_bytes() == b"old"
    assert (root / pipeline.EVIDENCE_DIR / "metadata.json").read_bytes() == b"old"
    assert not (root / ".reconstruction-publishing").exists()


def test_publication_rejects_competing_writer(tmp_path):
    lock = tmp_path / ".reconstruction-publishing"
    lock.mkdir()
    with pytest.raises(ValueError, match="Publicação já iniciada"):
        pipeline._publish(tmp_path / "other-writer", tmp_path)
    assert lock.is_dir()
