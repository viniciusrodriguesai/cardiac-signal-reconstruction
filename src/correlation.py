"""Correlação bidimensional não normalizada no domínio espacial."""

import numpy as np
from numpy.typing import ArrayLike, NDArray


def _matriz_real_2d(entrada: ArrayLike, nome: str) -> NDArray[np.float64]:
    """Valida uma matriz retangular e a converte para float64 sem modificá-la."""
    try:
        matriz = np.asarray(entrada)
    except (TypeError, ValueError) as erro:
        raise ValueError(f"{nome} deve formar uma matriz 2D retangular.") from erro

    if matriz.ndim != 2:
        raise ValueError(f"{nome} deve ter exatamente duas dimensões.")
    if matriz.size == 0:
        raise ValueError(f"{nome} deve ter pelo menos uma linha e uma coluna.")
    if matriz.dtype.kind not in "biuf":
        raise TypeError(f"{nome} deve conter valores reais ou booleanos.")

    # A conversão antecede os produtos, inclusive para intensidades uint8.
    with np.errstate(over="ignore", under="ignore"):
        matriz_float = matriz.astype(np.float64, copy=False)
    if not np.isfinite(matriz_float).all():
        raise ValueError(f"{nome} deve conter valores finitos na faixa de float64.")
    return matriz_float


def correlate2d(imagem: ArrayLike, mascara: ArrayLike) -> NDArray[np.float64]:
    """Soma os produtos entre a máscara e cada vizinhança da imagem.

    A saída é uma matriz float64 com as dimensões da imagem. Os coeficientes
    da máscara mantêm sua ordem e a soma usa os pesos fornecidos, sem divisão.
    Fora da imagem o valor é zero. A âncora de uma máscara m × n é
    (m // 2, n // 2), com índices a partir de zero. Em um eixo par, ela
    ocupa a segunda das duas posições centrais.

    As entradas são preservadas. Ambas devem ser matrizes 2D retangulares e
    não vazias, com valores numéricos reais ou booleanos. Para uma imagem
    colorida, converta para cinza ou processe cada canal fora desta função.

    Matrizes vazias, irregulares, com dimensões incompatíveis ou valores não
    finitos na conversão para float64 geram ValueError. Tipos de elementos
    incompatíveis geram TypeError. Overflow durante o cálculo gera
    OverflowError. Conversões, produtos e somas seguem a precisão de float64.
    """
    imagem_float = _matriz_real_2d(imagem, "A imagem")
    mascara_float = _matriz_real_2d(mascara, "A máscara")
    altura, largura = imagem_float.shape
    altura_mascara, largura_mascara = mascara_float.shape
    ancora_linha = altura_mascara // 2
    ancora_coluna = largura_mascara // 2

    # A imagem começa na âncora dentro da extensão. Os zeros que sobram abaixo
    # e à direita completam altura_mascara - 1 e largura_mascara - 1 por eixo.
    imagem_estendida = np.zeros(
        (altura + altura_mascara - 1, largura + largura_mascara - 1),
        dtype=np.float64,
    )
    imagem_estendida[
        ancora_linha : ancora_linha + altura,
        ancora_coluna : ancora_coluna + largura,
    ] = imagem_float

    # Percorrer somente as coordenadas originais produz exatamente altura × largura.
    resultado = np.empty((altura, largura), dtype=np.float64)
    try:
        with np.errstate(over="raise", invalid="raise", under="ignore"):
            for linha in range(altura):
                for coluna in range(largura):
                    soma = np.float64(0)
                    for linha_mascara in range(altura_mascara):
                        for coluna_mascara in range(largura_mascara):
                            # A janela começa em (linha, coluna) na imagem estendida.
                            # Usar a mesma ordem da máscara preserva a orientação.
                            pixel = imagem_estendida[
                                linha + linha_mascara, coluna + coluna_mascara
                            ]
                            peso = mascara_float[linha_mascara, coluna_mascara]
                            soma += pixel * peso
                    resultado[linha, coluna] = soma
    except FloatingPointError as erro:
        raise OverflowError("A correlação excedeu a faixa numérica de float64.") from erro

    return resultado
