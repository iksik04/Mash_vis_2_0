from enum import Enum, auto
import cv2
import numpy as np

import constants as c
from core.img_process import extract_build_context_objects
from models.img_context import RefContext
from models.roi import MultiROI, ROIValMode, SingleROI


class ROISubMode(Enum):
    GLOBAL = auto()
    CONTOUR = auto()
    OCR = auto()


def _clone_single_roi(roi: SingleROI, new_name: str | None = None) -> SingleROI:
    return SingleROI(
        name=new_name if new_name is not None else roi.name,
        offset=(float(roi.offset[0]), float(roi.offset[1])),
        width=float(roi.width),
        height=float(roi.height),
        rotation_angle=float(roi.rotation_angle),
        val_mode=roi.val_mode,
        OCR_expected_str=roi.OCR_expected_str,
        main_contour=roi.main_contour.copy() if roi.main_contour is not None else None,
        ocr_bin_threshold=roi.ocr_bin_threshold,
        cont_bin_threshold=roi.cont_bin_threshold,
        min_roi_contour_len=roi.min_roi_contour_len,
    )


class MultiROISession:
    """
    Manages a draft MultiROI and per-ROI sub-modes (GLOBAL / CONTOUR / OCR)
    """

    def __init__(
        self,
        ref_context: RefContext,
        multi_roi: MultiROI | None = None,
        ref_context_path: str = "",
    ):
        if ref_context is None or ref_context.bgr_img is None or ref_context.center is None:
            raise ValueError("Valid RefContext with center is required for MultiROISession")

        self._ref_context = ref_context
        self._sub_mode: ROISubMode = ROISubMode.GLOBAL
        self._selected_name: str | None = None

        # Working state during CONTOUR / OCR sub-mode editing
        self._draft_patch_bgr: np.ndarray | None = None
        self._draft_patch_bin: np.ndarray | None = None
        self._draft_contour: np.ndarray | None = None
        self._draft_cont_bin_threshold: int | None = None
        self._draft_min_roi_contour_len: int | None = None
        self._draft_ocr_bin_threshold: int | None = None
        self._draft_ocr_expected_str: str | None = None

        if multi_roi is not None:
            cloned_rois = {
                name: _clone_single_roi(roi) for name, roi in multi_roi.rois.items()
            }
            self._draft = MultiROI(
                ref_context_path=multi_roi.ref_context_path or ref_context_path,
                rois=cloned_rois,
            )
            if self._draft.rois:
                self._selected_name = next(iter(self._draft.rois.keys()))
        else:
            self._draft = MultiROI(ref_context_path=ref_context_path)

    # ------------------------------------------------------------------
    # State Properties & UI Guards
    # ------------------------------------------------------------------
    @property
    def ref_context(self) -> RefContext:
        return self._ref_context

    @property
    def multi_roi(self) -> MultiROI:
        return self._draft

    @property
    def sub_mode(self) -> ROISubMode:
        return self._sub_mode

    @property
    def is_global_mode(self) -> bool:
        return self._sub_mode == ROISubMode.GLOBAL

    @property
    def is_contour_mode(self) -> bool:
        return self._sub_mode == ROISubMode.CONTOUR

    @property
    def is_ocr_mode(self) -> bool:
        return self._sub_mode == ROISubMode.OCR

    @property
    def selected_name(self) -> str | None:
        return self._selected_name

    @property
    def selected_roi(self) -> SingleROI | None:
        if self._selected_name is None:
            return None
        return self._draft.get(self._selected_name)

    @property
    def has_selection(self) -> bool:
        return self.is_global_mode and self.selected_roi is not None

    @property
    def can_confirm_submode(self) -> bool:
        """True if active CONTOUR or OCR sub-mode has valid parameters to confirm."""
        if self._sub_mode == ROISubMode.CONTOUR:
            return self._draft_contour is not None
        if self._sub_mode == ROISubMode.OCR:
            return bool(self._draft_ocr_expected_str and self._draft_ocr_expected_str.strip())
        return False

    @property
    def is_valid(self) -> bool:
        """
        True when session can be globally confirmed:
        - Must be in GLOBAL mode
        - At least 1 SingleROI exists
        - Every SingleROI has a defined validation mode (CONTOUR or OCR)
        """
        if not self.is_global_mode or len(self._draft.rois) == 0:
            return False
        return all(roi.val_mode != ROIValMode.NONE for roi in self._draft.rois.values())

    # Sub-mode preview properties
    @property
    def submode_patch_bgr(self) -> np.ndarray | None:
        return self._draft_patch_bgr

    @property
    def submode_patch_bin(self) -> np.ndarray | None:
        return self._draft_patch_bin

    @property
    def submode_contour(self) -> np.ndarray | None:
        return self._draft_contour

    # ------------------------------------------------------------------
    # MultiROI Collection Operations (GLOBAL mode only)
    # ------------------------------------------------------------------
    def select_roi(self, name: str | None) -> None:
        self._ensure_global("select ROI")
        if name is None:
            self._selected_name = None
            return
        if name not in self._draft.rois:
            raise KeyError(f"ROI '{name}' not found in draft MultiROI")
        self._selected_name = name

    def add_roi(
        self,
        name: str | None = None,
        offset: tuple[float, float] = (0.0, 0.0),
        width: float = 100.0,
        height: float = 60.0,
        rotation_angle: float = 0.0,
    ) -> SingleROI:
        self._ensure_global("add ROI")
        roi_name = name if name is not None else self._generate_unique_name("ROI")
        roi = SingleROI(
            name=roi_name,
            offset=(float(offset[0]), float(offset[1])),
            width=float(width),
            height=float(height),
            rotation_angle=float(rotation_angle),
            val_mode=ROIValMode.NONE,
        )
        self._draft.add(roi, replace=False)
        self._selected_name = roi_name
        return roi

    def copy_roi(
        self,
        source_name: str | None = None,
        new_name: str | None = None,
        shift: tuple[float, float] = (20.0, 20.0),
    ) -> SingleROI:
        self._ensure_global("copy ROI")
        src_name = source_name if source_name is not None else self._selected_name
        if src_name is None or src_name not in self._draft.rois:
            raise KeyError("No valid source ROI selected to copy")

        src = self._draft.rois[src_name]
        target_name = new_name if new_name is not None else self._generate_unique_name(f"{src.name}_copy")
        cloned = _clone_single_roi(src, new_name=target_name)
        cloned.offset = (
            float(src.offset[0] + shift[0]),
            float(src.offset[1] + shift[1]),
        )
        # Shifted region no longer matches old contour -> reset validation mode
        cloned.val_mode = ROIValMode.NONE
        cloned.main_contour = None

        self._draft.add(cloned, replace=False)
        self._selected_name = target_name
        return cloned

    def delete_roi(self, name: str | None = None) -> None:
        self._ensure_global("delete ROI")
        target_name = name if name is not None else self._selected_name
        if target_name is None or target_name not in self._draft.rois:
            return

        self._draft.remove(target_name)
        if self._selected_name == target_name:
            self._selected_name = (
                next(reversed(self._draft.rois.keys())) if self._draft.rois else None
            )

    # ------------------------------------------------------------------
    # SingleROI Geometry Operations (GLOBAL mode only)
    # ------------------------------------------------------------------
    def update_geometry(
        self,
        name: str | None = None,
        offset: tuple[float, float] | None = None,
        width: float | None = None,
        height: float | None = None,
        rotation_angle: float | None = None,
    ) -> SingleROI:
        self._ensure_global("update ROI geometry")
        target_name = name if name is not None else self._selected_name
        if target_name is None or target_name not in self._draft.rois:
            raise KeyError("No valid ROI selected for geometry update")

        roi = self._draft.rois[target_name]
        changed = False

        if offset is not None:
            new_off = (float(offset[0]), float(offset[1]))
            if new_off != roi.offset:
                roi.offset = new_off
                changed = True
        if width is not None:
            new_w = float(width)
            if new_w != roi.width:
                roi.width = new_w
                changed = True
        if height is not None:
            new_h = float(height)
            if new_h != roi.height:
                roi.height = new_h
                changed = True
        if rotation_angle is not None:
            new_ang = float(rotation_angle)
            if new_ang != roi.rotation_angle:
                roi.rotation_angle = new_ang
                changed = True

        # Geometry change invalidates previously configured validation mode
        if changed:
            roi.val_mode = ROIValMode.NONE
            roi.main_contour = None

        return roi

    # ------------------------------------------------------------------
    # Sub-Mode: CONTOUR Edit
    # ------------------------------------------------------------------
    def start_contour_edit(self) -> None:
        self._ensure_global("start ContourEdit")
        roi = self.selected_roi
        if roi is None:
            raise RuntimeError("Select a SingleROI before starting ContourEdit")

        patch = roi.extract(self._ref_context.bgr_img, self._ref_context.center, delta_angle=0.0)
        if patch is None:
            raise RuntimeError("Failed to extract ROI patch for ContourEdit")
        self._draft_patch_bgr = patch
        self._draft_cont_bin_threshold = (
        roi.cont_bin_threshold
        if roi.cont_bin_threshold is not None
        else getattr(c, "ROI_CONT_BIN_THRESHOLD", 128)
        )
        self._draft_min_roi_contour_len = (
        roi.min_roi_contour_len
        if roi.min_roi_contour_len is not None
        else getattr(c, "ROI_MIN_CONTOUR_LEN", 30)
        )
        self._sub_mode = ROISubMode.CONTOUR
        self._rebuild_contour_draft()

    def update_contour_params(
        self,
        cont_bin_threshold: int | None = None,
        min_roi_contour_len: int | None = None,
        ) -> None:
        if self._sub_mode != ROISubMode.CONTOUR:
            raise RuntimeError("Not in CONTOUR edit mode")
        if cont_bin_threshold is not None:
            self._draft_cont_bin_threshold = int(cont_bin_threshold)
        if min_roi_contour_len is not None:
            self._draft_min_roi_contour_len = int(min_roi_contour_len)
        self._rebuild_contour_draft()

    def confirm_contour_edit(self) -> SingleROI:
        if self._sub_mode != ROISubMode.CONTOUR:
            raise RuntimeError("Not in CONTOUR edit mode")
        if not self.can_confirm_submode or self._draft_contour is None:
            raise RuntimeError("Cannot confirm ContourEdit without a valid contour")
        roi = self.selected_roi
        assert roi is not None
        roi.val_mode = ROIValMode.CONTOUR
        roi.cont_bin_threshold = self._draft_cont_bin_threshold
        roi.min_roi_contour_len = self._draft_min_roi_contour_len
        roi.main_contour = self._draft_contour.copy()
        roi.OCR_expected_str = None
        self._exit_submode()
        return roi
    
    def cancel_submode_edit(self) -> None:
        """
        Cancels CONTOUR or OCR sub-mode edit:
        Resets selected ROI validation mode to NONE and returns to GLOBAL.
        """
        if self._sub_mode == ROISubMode.GLOBAL:
            return
        roi = self.selected_roi
        if roi is not None:
            roi.val_mode = ROIValMode.NONE
            roi.main_contour = None
            roi.OCR_expected_str = None
        self._exit_submode()
    # ------------------------------------------------------------------
    # Sub-Mode: OCR Edit
    # ------------------------------------------------------------------
    def start_ocr_edit(self) -> None:
        self._ensure_global("start OCREdit")
        roi = self.selected_roi
        if roi is None:
            raise RuntimeError("Select a SingleROI before starting OCREdit")
        patch = roi.extract(self._ref_context.bgr_img, self._ref_context.center, delta_angle=0.0)
        if patch is None:
            raise RuntimeError("Failed to extract ROI patch for OCREdit")
        self._draft_patch_bgr = patch
        self._draft_ocr_bin_threshold = (
        roi.ocr_bin_threshold
        if roi.ocr_bin_threshold is not None
        else getattr(c, "ROI_OCR_BIN_THRESHOLD", 128)
        )
        self._draft_ocr_expected_str = roi.OCR_expected_str or ""
        self._sub_mode = ROISubMode.OCR
        self._rebuild_ocr_draft()

    def update_ocr_params(
        self,
        ocr_bin_threshold: int | None = None,
        expected_str: str | None = None,
        ) -> None:
        if self._sub_mode != ROISubMode.OCR:
            raise RuntimeError("Not in OCR edit mode")
        if ocr_bin_threshold is not None:
            self._draft_ocr_bin_threshold = int(ocr_bin_threshold)
        if expected_str is not None:
            self._draft_ocr_expected_str = str(expected_str)
        self._rebuild_ocr_draft()

    def confirm_ocr_edit(self) -> SingleROI:
        if self._sub_mode != ROISubMode.OCR:
            raise RuntimeError("Not in OCR edit mode")
        if not self.can_confirm_submode:
            raise RuntimeError("Cannot confirm OCREdit with empty expected string")
        roi = self.selected_roi
        assert roi is not None
        roi.val_mode = ROIValMode.OCR
        roi.ocr_bin_threshold = self._draft_ocr_bin_threshold
        roi.OCR_expected_str = self._draft_ocr_expected_str.strip()
        roi.main_contour = None
        self._exit_submode()
        return roi
    # ------------------------------------------------------------------
    # Final Commit
    # ------------------------------------------------------------------
    def to_multi_roi(self) -> MultiROI:
        """Return an independent copy of the draft MultiROI ready to commit."""
        if not self.is_valid:
            raise RuntimeError(
        "Cannot commit MultiROI (must be in GLOBAL mode, have >= 1 ROI, "
        "and every ROI must have CONTOUR or OCR mode confirmed)"
        )
        cloned_rois = {
        name: _clone_single_roi(roi) for name, roi in self._draft.rois.items()
        }
        return MultiROI(
        ref_context_path=self._draft.ref_context_path,
        rois=cloned_rois,
        )
    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------
    def _ensure_global(self, action: str) -> None:
        if self._sub_mode != ROISubMode.GLOBAL:
            raise RuntimeError(
        f"Cannot {action} while in {self._sub_mode.name} sub-mode. "
        "Confirm or cancel sub-mode first."
        )

    def _generate_unique_name(self, base: str) -> str:
        idx = 1
        while f"{base}{idx}" in self.draft.rois:
            idx += 1
        return f"{base}{idx}"
    
    def _rebuild_contour_draft(self) -> None:
        if self._draft_patch_bgr is None:
            return
        bin_img, ext_contour, _ = extract_build_context_objects(
            bgr_img=self._draft_patch_bgr,
            bin_threshold=self._draft_cont_bin_threshold,
            min_ext_contour_length=self._draft_min_roi_contour_len,
            )
        self._draft_patch_bin = bin_img
        self._draft_contour = ext_contour

    def _rebuild_ocr_draft(self) -> None:
        if self._draft_patch_bgr is None:
            return
        gray = (
        self._draft_patch_bgr
        if self._draft_patch_bgr.ndim == 2
        else cv2.cvtColor(self._draft_patch_bgr, cv2.COLOR_BGR2GRAY)
        )
        _, bin_img = cv2.threshold(gray, self._draft_ocr_bin_threshold, 255, cv2.THRESH_BINARY)
        self._draft_patch_bin = bin_img

    def _exit_submode(self) -> None:
        self._draft_patch_bgr = None
        self._draft_patch_bin = None
        self._draft_contour = None
        self._draft_cont_bin_threshold = None
        self._draft_min_roi_contour_len = None
        self._draft_ocr_bin_threshold = None
        self._draft_ocr_expected_str = None
        self._sub_mode = ROISubMode.GLOBAL