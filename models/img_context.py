from dataclasses import dataclass
import numpy as np

from ..core.img_process import get_angle, extract_build_context_objects
from ..core.geometry import normalize_angle_deg

@dataclass
class ImgContext:
    # core param
    bgr_img: np.ndarray

    # binarization params
    bin_threshold: int | None = None
    min_ext_contour_len: int | None = None

    # result of build
    bin_img: np.ndarray | None = None
    ext_contour: np.ndarray | None = None
    center: tuple | None = None

    # names to save
    bgr_img_name: str | None = None
    bin_img_name: str | None = None

    def build(self):
        self.bin_img, self.ext_contour, self.center = extract_build_context_objects(
            bgr_img=self.bgr_img,
            bin_threshold=self.bin_threshold,
            min_ext_contour_length=self.min_ext_contour_len,
        )


@dataclass
class RefContext(ImgContext):
    # path to save file
    file_path: str | None = None


@dataclass
class CurContext(ImgContext):
    # reference context
    reference: RefContext

    # angle between ref and cur img
    delta_angle: float | None = None

    def __post_init__(self):
        if not isinstance(self.reference, RefContext):
            raise TypeError("RefContext needed")

    def calc_delta_angle(self):
        if self.reference is not None:
            self.delta_angle = normalize_angle_deg(
                get_angle(self.reference.bgr_img, self.bgr_img)
            )