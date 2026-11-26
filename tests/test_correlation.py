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


@pytest.mark.parametrize(
    ("imagem", "mascara", "esperado"),
    [
        pytest.param([[-3, 2, 0]], [[-2]], [[6, -4, 0]], id="inteiros-com-sinal"),
        pytest.param([[True, False]], [[True]], [[1, 0]], id="booleanos"),
        pytest.param([[2.0 ** -500, 2.0 ** 500]], [[2.0]], [[2.0 ** -499, 2.0 ** 501]],
                     id="escalas-float64"),
    ],
)
def test_mascara_1x1(imagem, mascara, esperado):
    resposta = correlate2d(imagem, mascara)

    assert resposta.dtype == np.float64
    np.testing.assert_array_equal(resposta, esperado)


def test_produto_decimal_com_arredondamento():
    resposta = correlate2d([[0.1]], [[0.2]])

    np.testing.assert_allclose(resposta, [[0.02]], rtol=1e-12, atol=1e-12)


def test_centro_bordas_e_cantos_de_imagem_constante():
    imagem = np.full((3, 4), 2)
    mascara = np.ones((3, 3))
    # O canto recebe 4 pixels válidos, a borda 6 e o interior 9.
    esperado = [[8, 12, 12, 8], [12, 18, 18, 12], [8, 12, 12, 8]]

    resposta = correlate2d(imagem, mascara)

    assert resposta.shape == imagem.shape
    np.testing.assert_array_equal(resposta, esperado)


def test_orientacao_e_ancora_da_mascara_2x2():
    imagem = [[1, 2], [3, 4]]
    mascara = [[1, 2], [3, 4]]
    # O último pixel dá 1*1 + 2*2 + 3*3 + 4*4 = 30. Inverter daria 20.
    esperado = [[4, 11], [14, 30]]

    resposta = correlate2d(imagem, mascara)

    np.testing.assert_array_equal(resposta, esperado)
