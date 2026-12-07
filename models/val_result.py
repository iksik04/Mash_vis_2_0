from dataclasses import dataclass, field
import numpy as np

@dataclass
class ValResult:
    # val overall
    ok: bool
    stage: str
    rois: dict = field(default_factory=dict)
    message: str = ""
    # ext contour
    ext_contour_ok: bool | None = None
    # ROIs
    roi_contour_ok: dict = field(default_factory=dict)
    roi_symbols_ok: dict = field(default_factory=dict)
    # render info
    cur_center: tuple | None = None
    delta_angle: float | None = None
    cur_ext_contour: np.ndarray | None = None
    symbols_info: dict = field(default_factory=dict) # {"expected": ..., "recognized": ...}
    roi_contours: dict = field(default_factory=dict) # in patch coords

