from dataclasses import dataclass, field
from enum import Enum
from typing import Any
import numpy as np


class ROIValMode(Enum):
    NONE = "none"         # Validation mode is not configured for this ROI
    CONTOUR = "contour"   # Validate by matching contour inside the ROI patch
    OCR = "ocr"           # Validate by optical character recognition


class PreprocessFilterType(Enum):
    GAUSSIAN_BLUR = "gaussian_blur"
    MEDIAN_BLUR = "median_blur"
    CLAHE = "clahe"
    SHARPEN = "sharpen"
    # Extensible with additional image filters


@dataclass
class PreprocessStep:
    """Single step in an image preprocessing pipeline."""
    filter_type: PreprocessFilterType
    params: dict[str, Any] = field(default_factory=dict)
    enabled: bool = True


@dataclass
class ROIValRule:
    """Validation rule and reference data for a single SingleROI zone."""
    val_mode: ROIValMode = ROIValMode.NONE

    # Local preprocessing pipeline applied to the extracted ROI patch
    preprocess_steps: list[PreprocessStep] = field(default_factory=list)

    # Parameters, threshold, and reference contour for CONTOUR mode
    cont_bin_threshold: int | None = None
    min_roi_contour_len: int | None = None
    contour_match_threshold: float | None = None
    main_contour: np.ndarray | None = None

    # Parameters and expected string for OCR mode
    ocr_bin_threshold: int | None = None
    OCR_expected_str: str | None = None


@dataclass
class ValProtocol:
    """Complete validation recipe combining references, preprocessing, thresholds, and ROI rules."""

    # Paths to base entity files
    ref_context_path: str | None = None
    multi_roi_path: str | None = None

    # Full-frame preprocessing pipeline (ordered list of filter steps)
    preprocess_steps: list[PreprocessStep] = field(default_factory=list)

    # Global external contour validation threshold
    ext_contour_match_threshold: float | None = None

    # Per-ROI validation rules mapped by ROI name: {roi_name: ROIValRule}
    roi_rules: dict[str, ROIValRule] = field(default_factory=dict)

    # ------------------------------------------------------------------
    # Helper methods for managing ROI rules
    # ------------------------------------------------------------------
    def set_rule(self, roi_name: str, rule: ROIValRule) -> None:
        """Assign or replace a validation rule for the specified ROI."""
        self.roi_rules[roi_name] = rule

    def get_rule(self, roi_name: str) -> ROIValRule | None:
        """Return the validation rule for `roi_name`, or None if not found."""
        return self.roi_rules.get(roi_name)

    def remove_rule(self, roi_name: str) -> None:
        """Remove the validation rule for `roi_name` if it exists."""
        self.roi_rules.pop(roi_name, None)
