"""Máscaras e filtros espaciais para imagens bidimensionais."""

from numbers import Integral, Real

import numpy as np
from numpy.typing import ArrayLike, NDArray

from src.correlation import correlate2d


def gaussian_kernel(
    size: int | tuple[int, int], sigma: float
) -> NDArray[np.float64]:
    """Amostra uma Gaussiana 2D centrada e retorna pesos com soma unitária.

    size é um lado quadrado ou a tupla (altura, largura), ambos ímpares e
    positivos. sigma é o desvio padrão isotrópico em pixels e deve ser
    positivo, finito e representável em float64.
    """
    shape = size if isinstance(size, tuple) else (size, size)
    if len(shape) != 2:
        raise ValueError("Informe a altura e a largura da máscara.")
    if any(
        isinstance(length, (bool, np.bool_)) or not isinstance(length, Integral)
        for length in shape
    ):
        raise TypeError("As dimensões da máscara devem ser inteiras.")
    height, width = map(int, shape)
    if any(length < 1 or length % 2 == 0 for length in (height, width)):
        raise ValueError("As dimensões da máscara devem ser ímpares e positivas.")
    if isinstance(sigma, (bool, np.bool_)) or not isinstance(sigma, Real):
        raise TypeError("Sigma deve ser um número real.")
    try:
        scale = float(sigma)
    except OverflowError as error:
        raise ValueError("Sigma deve ser finito e positivo em float64.") from error
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Sigma deve ser finito e positivo em float64.")

    y = np.arange(height, dtype=np.float64) - height // 2
    x = np.arange(width, dtype=np.float64) - width // 2
    # O prefator contínuo cancela na divisão pela soma discreta. Escalar
    # antes do quadrado mantém o centro válido para sigmas muito pequenos.
    with np.errstate(over="ignore", under="ignore"):
        distance_squared = (y[:, None] / scale) ** 2 + (x[None, :] / scale) ** 2
        weights = np.exp(-0.5 * distance_squared)
    return weights / weights.sum()


def gaussian_filter(
    image: ArrayLike, size: int | tuple[int, int], sigma: float
) -> NDArray[np.float64]:
    """Suaviza uma imagem 2D com a correlação espacial do grupo.

    A saída tem a mesma forma da entrada e é float64. A extensão por zeros
    reduz o valor nas margens de regiões constantes não nulas, pois os pesos
    que alcançam o exterior continuam na máscara e multiplicam zero.
    """
    return correlate2d(image, gaussian_kernel(size, sigma))
