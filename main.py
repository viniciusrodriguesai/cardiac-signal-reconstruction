"""Exporta os WAVs a partir das três séries calibradas da Etapa 7."""

from pathlib import Path

from src.audio_export import reconstruct_audio


if __name__ == "__main__":
    outputs = Path(__file__).resolve().parent / "outputs"
    metadata = reconstruct_audio(outputs)
    for result in metadata["results"]:
        header = result["header"]
        print(f"{outputs / 'audio' / (result['signal'] + '.wav')} | "
              f"{header['frame_count']} frames, {header['sample_rate_hz']} Hz, "
              f"PCM {header['bits_per_sample']} bits mono, {header['duration_seconds']:.3f} s")
