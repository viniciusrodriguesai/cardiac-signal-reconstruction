"""Oráculos manuais e propriedades da correlação 2D."""

import numpy as np
import pytest

from src.correlation import correlate2d


@pytest.mark.parametrize(
    "mascara",
    [
        pytest.param([[1]], id="1x1"),
        pytest.param([[0, 0, 0], [0, 1, 0], [0, 0, 0]], id="3x3"),
    ],
)
def test_mascara_identidade(mascara):
    imagem = [[0, 2, -3], [4, 5, 6]]

    resposta = correlate2d(imagem, mascara)

    np.testing.assert_array_equal(resposta, imagem)


@pytest.mark.parametrize("forma", [(1, 1), (2, 4), (3, 3)])
def test_mascara_de_zeros(forma):
    imagem = [[1, -2, 3], [4, 5, -6]]

    resposta = correlate2d(imagem, np.zeros(forma))

    np.testing.assert_array_equal(resposta, [[0, 0, 0], [0, 0, 0]])
