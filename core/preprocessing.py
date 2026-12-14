from typing import Any
import numpy as np
from models.val_protocol import PreprocessFilterType, PreprocessStep


def gauss_filter(img: np.ndarray, params: dict[str, Any]) -> np.ndarray:
    return img


def median_filter(img: np.ndarray, params: dict[str, Any]) -> np.ndarray:
    return img


def clahe_filter(img: np.ndarray, params: dict[str, Any]) -> np.ndarray:
    return img


def sharpen_filter(img: np.ndarray, params: dict[str, Any]) -> np.ndarray:
    return img


_FILTER_DISPATCH = {
    PreprocessFilterType.GAUSSIAN_BLUR: gauss_filter,
    PreprocessFilterType.MEDIAN_BLUR: median_filter,
    PreprocessFilterType.CLAHE: clahe_filter,
    PreprocessFilterType.SHARPEN: sharpen_filter,
}


def apply_preprocessing(img: np.ndarray, steps: list[PreprocessStep]) -> np.ndarray:
    """Sequentially apply all enabled preprocessing steps to a copy of `img`."""
    if img is None:
        return None
    result = img.copy()
    for step in steps:
        if not step.enabled:
            continue
        fn = _FILTER_DISPATCH.get(step.filter_type)
        if fn is not None:
            result = fn(result, step.params)
    return result