"""Reconstrói Normal, Still e VSD desde a Figure1.png."""

import argparse
from pathlib import Path

from src.pipeline import EVIDENCE_DIR, PipelineError, run_pipeline


def main() -> None:
    """Lê os caminhos e apresenta o progresso da execução."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/Figure1.png"),
                        help="imagem PNG de entrada (padrão: data/raw/Figure1.png)")
    parser.add_argument("--output", type=Path, default=Path("outputs"),
                        help="diretório dos resultados (padrão: outputs)")
    parser.add_argument("--font", help="caminho para uma fonte TTF de dígitos tabulares")
    args = parser.parse_args()

    try:
        metadata = run_pipeline(args.input, args.output, font_path=args.font,
                                progress=lambda stage: print(stage, flush=True))
    except PipelineError as error:
        parser.exit(1, f"Falha na reconstrução: {error}\n")
    for result in metadata["results"]:
        header = result["header"]
        print(f"{args.output / 'audio' / (result['signal'] + '.wav')} | "
              f"{header['frame_count']} frames, {header['sample_rate_hz']} Hz, "
              f"PCM {header['bits_per_sample']} bits mono, {header['duration_seconds']:.3f} s")
    print(f"Evidências: {args.output / EVIDENCE_DIR}")
    print(f"Tempo total do pipeline: {metadata['elapsed_seconds']:.3f} s")


if __name__ == "__main__":
    main()
