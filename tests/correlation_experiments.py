"""Executa C13 com os anexos locais e guarda a evidência em outputs/."""

import hashlib
import json
import math
from pathlib import Path
from time import perf_counter

import matplotlib
import numpy as np
from PIL import Image

from src.correlation import correlate2d

matplotlib.use("Agg")
from matplotlib import pyplot as plt


RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "outputs/intermediate/correlation_tests"
ANEXOS = {
    "Shapes.png": (
        4558, "b2fe5f8d2935673e89ad587f0ee1096bcdb152ca328b0a35d51e79edd5c4c69d",
        "PNG", (800, 400),
    ),
    "testpat.1k.color2.tif": (
        263204, "57ae2162d0fb1faf347cb05871fc459882f26767d6d3533321f0c632770443b4",
        "TIFF", (1024, 1024),
    ),
}
MASCARAS = {
    "identidade_1x1": np.array([[1]], dtype=np.float64),
    "identidade_3x3": np.array([[0, 0, 0], [0, 1, 0], [0, 0, 0]], dtype=np.float64),
    "media": np.full((3, 3), 1 / 9),
    "gaussiana": np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]]) / 16,
    "sobel_horizontal": np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float64),
    "sobel_vertical": np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64),
    "assimetrica": np.array([[0, 0, 0, 0], [0, 0, 0, 1]], dtype=np.float64),
}


def ler_anexo(nome):
    caminho = RAIZ / "data/test_images" / nome
    tamanho, hash_esperado, formato, dimensoes = ANEXOS[nome]
    dados = caminho.read_bytes()
    if len(dados) != tamanho or hashlib.sha256(dados).hexdigest() != hash_esperado:
        raise ValueError(f"Bytes divergentes do inventário da Etapa 1: {nome}")

    with Image.open(caminho) as imagem:
        if (imagem.format, imagem.size, imagem.mode, imagem.n_frames) != (
            formato, dimensoes, "RGB", 1,
        ):
            raise ValueError(f"Formato, tamanho, modo ou número de quadros inválido: {nome}")
        imagem.verify()
    with Image.open(caminho) as imagem:
        imagem.load()
        return np.asarray(imagem), np.asarray(imagem.convert("L"))


def oraculo_local(cinza, mascara, linha, coluna):
    """Soma apenas a interseção válida, com índices da imagem sem padding."""
    m, n = mascara.shape
    inicio_linha, inicio_coluna = linha - m // 2, coluna - n // 2
    return math.fsum(
        int(cinza[i, j]) * float(mascara[i - inicio_linha, j - inicio_coluna])
        for i in range(max(0, inicio_linha), min(cinza.shape[0], inicio_linha + m))
        for j in range(max(0, inicio_coluna), min(cinza.shape[1], inicio_coluna + n))
    )


def validar(cinza, mascara, resposta, nome):
    assert resposta.shape == cinza.shape
    assert resposta.dtype == np.float64
    assert np.isfinite(resposta).all()
    if nome.startswith("identidade"):
        np.testing.assert_array_equal(resposta, cinza)
    if nome == "assimetrica":
        np.testing.assert_array_equal(resposta[:, :-1], cinza[:, 1:])
        np.testing.assert_array_equal(resposta[:, -1], np.zeros(cinza.shape[0]))

    altura, largura = cinza.shape
    linhas = [0, 1, altura // 4, altura // 2, 3 * altura // 4, altura - 2, altura - 1]
    colunas = [0, 1, largura // 4, largura // 2, 3 * largura // 4, largura - 2, largura - 1]
    pontos = {(i, j) for i in linhas for j in colunas}
    pontos.add(np.unravel_index(resposta.argmin(), resposta.shape))
    pontos.add(np.unravel_index(resposta.argmax(), resposta.shape))
    maior_erro = max(
        abs(float(resposta[i, j]) - oraculo_local(cinza, mascara, i, j))
        for i, j in pontos
    )
    assert maior_erro <= 1e-12
    limite_minimo = 255 * mascara[mascara < 0].sum()
    limite_maximo = 255 * mascara[mascara > 0].sum()
    assert resposta.min() >= limite_minimo - 1e-12
    assert resposta.max() <= limite_maximo + 1e-12
    return len(pontos), maior_erro


def salvar_painel(caminho, rgb, cinza, mascara, resposta, nome):
    sobel = nome.startswith("sobel")
    figura, eixos = plt.subplots(2, 3, figsize=(13, 8), layout="constrained")
    figura.suptitle(f"{caminho.stem} | {nome}")
    eixos[0, 0].imshow(rgb, interpolation="nearest")
    eixos[0, 0].set_title("Original RGB")
    eixos[0, 1].imshow(cinza, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
    eixos[0, 1].set_title("Entrada em cinza (0–255)")
    eixos[0, 2].imshow(
        np.abs(resposta) if sobel else resposta, cmap="gray",
        vmin=0, vmax=1020 if sobel else 255, interpolation="nearest",
    )
    eixos[0, 2].set_title("Processada |G| (0–1020)" if sobel else "Processada (0–255)")

    eixo_mascara = eixos[1, 0]
    limite_peso = max(1, np.abs(mascara).max())
    eixo_mascara.imshow(mascara, cmap="RdBu_r", vmin=-limite_peso, vmax=limite_peso)
    for (i, j), peso in np.ndenumerate(mascara):
        eixo_mascara.text(
            j, i, f"{peso:.4g}", ha="center", va="center",
            color="white" if abs(peso) >= 0.65 * limite_peso else "black",
        )
    eixo_mascara.set_title(f"Máscara {mascara.shape[0]} × {mascara.shape[1]}")

    eixo_resposta = eixos[1, 1]
    mapa = eixo_resposta.imshow(
        resposta, cmap="RdBu_r" if sobel else "gray",
        vmin=-1020 if sobel else 0, vmax=1020 if sobel else 255, interpolation="nearest",
    )
    eixo_resposta.set_title("Resposta numérica da correlação")
    figura.colorbar(mapa, ax=eixo_resposta, shrink=0.75)
    eixos[1, 2].text(
        0, 0.5, f"Mínimo {resposta.min():.6g}\nMáximo {resposta.max():.6g}\n"
        "Resposta integral em float64 no .npy.",
        va="center", transform=eixos[1, 2].transAxes,
    )
    for eixo in eixos.flat:
        eixo.set_axis_off()
    figura.savefig(caminho, dpi=120)
    plt.close(figura)


def executar():
    """Verifica os dois anexos antes de medir uma chamada inteira por máscara."""
    anexos = {nome: ler_anexo(nome) for nome in ANEXOS}
    SAIDA.mkdir(parents=True, exist_ok=True)
    registros = []
    for arquivo, (rgb, cinza) in anexos.items():
        for nome, mascara in MASCARAS.items():
            inicio = perf_counter()
            resposta = correlate2d(cinza, mascara)
            segundos = perf_counter() - inicio
            pontos, maior_erro = validar(cinza, mascara, resposta, nome)
            base = SAIDA / f"{Path(arquivo).stem}_{nome}"
            caminho_npy = base.with_name(base.name + ".npy")
            np.save(caminho_npy, resposta, allow_pickle=False)
            np.testing.assert_array_equal(np.load(caminho_npy, allow_pickle=False), resposta)
            salvar_painel(base.with_name(base.name + ".png"), rgb, cinza, mascara, resposta, nome)
            registros.append({
                "arquivo": arquivo, "mascara": nome, "imagem_hw": cinza.shape,
                "mascara_mn": mascara.shape, "pesos": mascara.tolist(),
                "dtype_entrada": str(cinza.dtype), "dtype_mascara": str(mascara.dtype),
                "dtype_resposta": str(resposta.dtype),
                "min_entrada": int(cinza.min()), "max_entrada": int(cinza.max()),
                "min": float(resposta.min()), "max": float(resposta.max()),
                "segundos": segundos, "produtos": cinza.size * mascara.size,
                "pontos_oraculo": pontos, "erro_absoluto_maximo": maior_erro,
            })
            print(f"{arquivo} {nome}: {segundos:.6f}s, {pontos} pontos conferidos", flush=True)

    (SAIDA / "medicoes.json").write_text(
        json.dumps(registros, indent=2) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    executar()
