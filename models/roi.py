from dataclasses import dataclass, field
from enum import Enum
import cv2
import numpy as np
import constants as c
from core.geometry import rot_matrix_deg, rect_corners

class ROIValMode(Enum):
    NONE = "none"
    CONTOUR = "contour"
    OCR = "ocr"

@dataclass
class SingleROI:
    # core param - unic name
    name: str

    # geometry
    offset: tuple
    width: float
    height: float
    rotation_angle: float = 0.0

    # validation mode
    val_mode: ROIValMode = ROIValMode.NONE

    # validation data
    OCR_expected_str: str | None = None
    main_contour: np.ndarray | None = None
    # ...additional data possible

    # validation params
    ocr_bin_threshold: int | None = None
    cont_bin_threshold: int | None = None
    min_roi_contour_len: int | None = None
    # ...additional params possible

    """
    World-space center of this ROI for a given reference center and rotation.

    `offset` is rotated by `delta_angle` and added to `ref_center`.
    """
    def roi_center_at(self, ref_center, delta_angle=0.0):
        R = rot_matrix_deg(delta_angle)
        return np.asarray(ref_center, np.float32) + R @ np.asarray(self.offset, np.float32)

    """
    World-space corners, center and rotation matrix of this ROI.

    Returns
    -------
    (corners, roi_center, R_roi)
        corners   : int32 array of 4 points (TL, TR, BR, BL)
        roi_center: float32 center in world coordinates
        R_roi     : 2x2 rotation matrix for (delta_angle + rotation_angle)
    """
    def corners_at(self, ref_center, delta_angle=0.0):
        roi_center = self.roi_center_at(ref_center, delta_angle)
        angle_rad = np.radians(delta_angle + self.rotation_angle)
        corners = rect_corners(float(roi_center[0]), float(roi_center[1]),
                               self.width, self.height, angle_rad)
        return np.intp(corners), roi_center, rot_matrix_deg(delta_angle + self.rotation_angle)

    """
    Extract the ROI patch from `frame` as an upright image of size (w, h).

    Uses a warp affine that maps the rotated ROI back to an axis-aligned
    rectangle. Returns None if `frame` is None or the ROI has non-positive size.
    """
    def extract(self, frame, ref_center, delta_angle=0.0):
        if frame is None:
            return None

        _, roi_center, R_roi = self.corners_at(ref_center, delta_angle)
        w, h = int(round(self.width)), int(round(self.height))
        if w <= 0 or h <= 0:
            return None

        Rt = R_roi.T
        M = np.zeros((2, 3), np.float32)
        M[:, :2] = Rt
        M[:, 2] = np.array([w / 2, h / 2], np.float32) - Rt @ roi_center

        roi = cv2.warpAffine(frame, M, (w, h),
                             flags=cv2.INTER_CUBIC,
                             borderMode=cv2.BORDER_REPLICATE)
        return roi if roi.size > 0 else None

    """
    Draw this ROI (outline, center marker, label) on a copy of `frame`.

    Returns the annotated copy, or None if `frame` is None.
    """
    def render(self, frame, ref_center, delta_angle=0.0,
               name=None, color=c.BLUE, width=c.ROI_LINE_WIDTH):
        if frame is None:
            return None

        corners, roi_center, _ = self.corners_at(ref_center, delta_angle)
        label = self.name if name is None else name

        vis = frame.copy()
        cv2.polylines(vis, [corners.reshape(-1, 1, 2)], True, color, width)
        cv2.drawMarker(vis, tuple(map(int, roi_center)),
                       color, cv2.MARKER_CROSS, 12, width)
        cv2.putText(vis, label, tuple(map(int, corners[0])),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, c.GREEN, 2, cv2.LINE_AA)
        return vis



@dataclass
class MultiROI:
    # core field: ref context
    ref_context_path: str

    rois: dict = field(default_factory=dict)

    #-------------------------------------------------------------------------
    # Single ROI operations
    #-------------------------------------------------------------------------
    def add(self, roi, replace=False):
        """Add roi to the container"""
        if not replace and roi.name in self.rois:
            raise KeyError("--ERR: MultiROI ROI '%s' already exists" % roi.name)
        self.rois[roi.name] = roi

    def remove(self, name):
        """Remove roi from the container"""
        self.rois.pop(name, None)

    def get(self, name):
        """Return the ROI named `name`, or None if it does not exist."""
        return self.rois.get(name)
    