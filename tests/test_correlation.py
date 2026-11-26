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


@pytest.mark.parametrize(
    ("imagem", "mascara", "esperado"),
    [
        pytest.param(
            [[1, 2, 3], [4, 5, 6]], [[1, 0, 0, -1], [2, 0, 3, 0]],
            [[3, 6, 11], [10, 12, 27]], id="mascara-2x4",
        ),
        pytest.param(
            [[1.5, -2, 0.5], [3, 0.25, -1]], [[0.5, -1, 2], [-2, 0.25, 1.5]],
            [[-2.625, -2.75, 4.125], [-4.375, -3.6875, -2.25]], id="mascara-2x3",
        ),
        pytest.param([[1, 2, 4]], [[-1, 0, 2]], [[4, 7, -2]], id="imagem-1xN"),
        pytest.param([[1], [2], [4]], [[-1], [0], [2]], [[4], [7], [-2]], id="imagem-Nx1"),
        pytest.param([[1, 2], [3, 4]], np.ones((3, 5)), [[10, 10], [10, 10]], id="mascara-3x5"),
        pytest.param([[1, 2], [3, 4]], np.ones((5, 3)), [[10, 10], [10, 10]], id="mascara-5x3"),
        pytest.param([[7]], [[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[35]], id="imagem-1x1"),
    ],
)
def test_mascaras_retangulares_e_imagens_degeneradas(imagem, mascara, esperado):
    resposta = correlate2d(imagem, mascara)

    assert resposta.shape == np.shape(imagem)
    np.testing.assert_array_equal(resposta, esperado)


def test_linearidade_na_imagem():
    imagem_a = np.array([[1, 2], [3, 4]])
    imagem_b = np.array([[0, -1], [2, 1]])
    mascara = [[1, 2], [3, 4]]
    esperado = [[8, 34], [4, 36]]

    combinada = correlate2d(2 * imagem_a - 3 * imagem_b, mascara)
    resposta_a = correlate2d(imagem_a, mascara)
    resposta_b = correlate2d(imagem_b, mascara)

    np.testing.assert_array_equal(combinada, esperado)
    np.testing.assert_array_equal(2 * resposta_a - 3 * resposta_b, esperado)


@pytest.mark.parametrize("gravavel", [True, False], ids=["gravavel", "somente-leitura"])
def test_preservacao_das_entradas(gravavel):
    imagem = np.array([[1.0, 2.0], [3.0, 4.0]])[:, ::-1]
    mascara = np.array([[1.0, 2.0], [3.0, 4.0]]).T
    imagem.setflags(write=gravavel)
    mascara.setflags(write=gravavel)
    copia_imagem, copia_mascara = imagem.copy(), mascara.copy()

    resposta = correlate2d(imagem, mascara)

    np.testing.assert_array_equal(resposta, [[8, 8], [22, 25]])
    np.testing.assert_array_equal(imagem, copia_imagem)
    np.testing.assert_array_equal(mascara, copia_mascara)
    assert imagem.flags.writeable == mascara.flags.writeable == gravavel
    assert not np.shares_memory(resposta, imagem)
    assert not np.shares_memory(resposta, mascara)


def test_uint8_convertido_antes_do_produto_e_da_soma():
    imagem = np.array([[255, 255]], dtype=np.uint8)
    mascara = np.array([[255, 255]], dtype=np.uint8)

    resposta = correlate2d(imagem, mascara)

    assert resposta.dtype == np.float64
    np.testing.assert_array_equal(resposta, [[65025, 130050]])


@pytest.mark.parametrize(
    ("imagem", "mascara"),
    [
        pytest.param([[1e308]], [[2]], id="produto"),
        pytest.param([[1e308, 1e308]], [[1, 1]], id="soma"),
    ],
)
def test_overflow_float64(imagem, mascara):
    with pytest.raises(OverflowError, match="float64"):
        correlate2d(imagem, mascara)


@pytest.mark.parametrize(
    ("argumento", "origem"), [(0, "A imagem"), (1, "A máscara")], ids=["imagem", "mascara"],
)
@pytest.mark.parametrize(
    ("invalido", "excecao", "motivo"),
    [
        pytest.param(np.empty((0, 2)), ValueError, "pelo menos uma", id="zero-linhas"),
        pytest.param(np.empty((2, 0)), ValueError, "pelo menos uma", id="zero-colunas"),
        pytest.param(4, ValueError, "duas dimensões", id="escalar"),
        pytest.param([1, 2], ValueError, "duas dimensões", id="vetor"),
        pytest.param(np.zeros((2, 2, 3)), ValueError, "duas dimensões", id="3d"),
        pytest.param([[1, 2], [3]], ValueError, "retangular", id="irregular"),
        pytest.param([[np.nan]], ValueError, "finitos", id="nan"),
        pytest.param([[np.inf]], ValueError, "finitos", id="mais-inf"),
        pytest.param([[-np.inf]], ValueError, "finitos", id="menos-inf"),
        pytest.param([["1"]], TypeError, "reais ou booleanos", id="texto"),
        pytest.param([[1 + 2j]], TypeError, "reais ou booleanos", id="complexo"),
        pytest.param(np.array([[1]], dtype=object), TypeError, "reais ou booleanos", id="objeto"),
        pytest.param([[None]], TypeError, "reais ou booleanos", id="nulo"),
        pytest.param(np.array([["2026-11-26"]], dtype="datetime64[D]"),
                     TypeError, "reais ou booleanos", id="data"),
    ],
)
def test_rejeita_entrada_invalida(argumento, origem, invalido, excecao, motivo):
    entradas = [[[1]], [[1]]]
    entradas[argumento] = invalido

    with pytest.raises(excecao, match=f"^{origem}.*{motivo}"):
        correlate2d(*entradas)


@pytest.mark.parametrize(
    ("vizinhanca", "horizontal", "vertical"),
    [
        pytest.param([[10, 10, 10]] * 3, 0, 0, id="constante"),
        pytest.param([[0, 10, 10]] * 3, 0, 40, id="claro-a-direita"),
        pytest.param([[10, 10, 10], [0, 10, 10], [0, 0, 10]], -30, 30, id="diagonal"),
        pytest.param([[10, 10, 10], [10, 10, 10], [0, 0, 0]], -40, 0, id="escuro-abaixo"),
        pytest.param([[10, 10, 0]] * 3, 0, -40, id="escuro-a-direita"),
    ],
)
def test_sobel_no_centro_das_vizinhancas_dos_slides(vizinhanca, horizontal, vertical):
    mascara_horizontal = [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]
    mascara_vertical = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]

    assert correlate2d(vizinhanca, mascara_horizontal)[1, 1] == horizontal
    assert correlate2d(vizinhanca, mascara_vertical)[1, 1] == vertical
