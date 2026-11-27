"""Cria prévias de escuta com repetições exatas dos três WAVs oficiais."""

import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
import wave

from src.audio_export import CHANNELS, SAMPLE_COUNT, SAMPLE_RATE, SAMPLE_WIDTH, SIGNAL_NAMES


REPEATS = 3
REPEAT_GAP_FRAMES = SAMPLE_RATE // 4
SECTION_GAP_FRAMES = SAMPLE_RATE * 3 // 4


def _read_payload(path: Path) -> bytes:
    with wave.open(str(path), "rb") as reader:
        actual = (reader.getnchannels(), reader.getsampwidth(), reader.getframerate(),
                  reader.getnframes(), reader.getcomptype())
        expected = (CHANNELS, SAMPLE_WIDTH, SAMPLE_RATE, SAMPLE_COUNT, "NONE")
        if actual != expected:
            raise ValueError(f"Parâmetros inesperados em {path}.")
        payload = reader.readframes(SAMPLE_COUNT)
    if len(payload) != SAMPLE_COUNT * SAMPLE_WIDTH * CHANNELS:
        raise ValueError(f"Dados incompletos em {path}.")
    return payload


def _write_preview(path: Path, payload: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            with wave.open(stream, "wb") as writer:
                writer.setparams((CHANNELS, SAMPLE_WIDTH, SAMPLE_RATE, 0, "NONE", ""))
                writer.writeframes(payload)
            stream.close()
            temporary.replace(path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


def make_previews(output_root: Path) -> tuple[Path, ...]:
    """Repete cada trecho três vezes mantendo os códigos PCM e o ganho."""
    gap = bytes(REPEAT_GAP_FRAMES * SAMPLE_WIDTH * CHANNELS)
    section_gap = bytes(SECTION_GAP_FRAMES * SAMPLE_WIDTH * CHANNELS)
    repeated = [gap.join([_read_payload(output_root / "audio" / f"{name}.wav")] * REPEATS)
                for name in SIGNAL_NAMES]
    directory = output_root / "audio_preview"
    directory.mkdir(parents=True, exist_ok=True)
    previews = tuple(directory / f"{name}_preview.wav" for name in (*SIGNAL_NAMES, "comparison"))
    for path, payload in zip(previews, (*repeated, section_gap.join(repeated)), strict=True):
        _write_preview(path, payload)
    return previews


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    arguments = parser.parse_args()
    try:
        for preview in make_previews(arguments.output):
            print(preview)
    except (OSError, ValueError, wave.Error) as error:
        parser.exit(1, f"Falha ao gerar prévias: {error}\n")
