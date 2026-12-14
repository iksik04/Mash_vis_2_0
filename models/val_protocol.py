from dataclasses import dataclass

@dataclass
class ValProtocol():

    # filenames
    ref_context_path: str | None = None
    multi_roi_path: str | None = None

    # validation thresholds

    # external contour
    ext_contour_match_threshold: float | None = None

    # ROI contour
    roi_ext_contour_match_threshold: float | None = None

    # global OCR allowlist
    OCR_allowlist: str | None = None