import copy
from enum import Enum, auto
from typing import Any
import cv2
import numpy as np

import constants as c
from core.img_process import extract_build_context_objects
from core.preprocessing import apply_preprocessing
from models.img_context import RefContext
from models.roi import MultiROI
from models.val_protocol import (
    PreprocessFilterType,
    PreprocessStep,
    ROIValMode,
    ROIValRule,
    ValProtocol,
)


class ProtocolSubMode(Enum):
    GLOBAL = auto()
    CONTOUR = auto()
    OCR = auto()


def _clone_steps(steps: list[PreprocessStep]) -> list[PreprocessStep]:
    return [
        PreprocessStep(
            filter_type=s.filter_type,
            params=copy.deepcopy(s.params),
            enabled=bool(s.enabled),
        )
        for s in steps
    ]


def _clone_rule(rule: ROIValRule) -> ROIValRule:
    return ROIValRule(
        val_mode=rule.val_mode,
        preprocess_steps=_clone_steps(rule.preprocess_steps),
        cont_bin_threshold=rule.cont_bin_threshold,
        min_roi_contour_len=rule.min_roi_contour_len,
        contour_match_threshold=rule.contour_match_threshold,
        main_contour=rule.main_contour.copy() if rule.main_contour is not None else None,
        ocr_bin_threshold=rule.ocr_bin_threshold,
        OCR_expected_str=rule.OCR_expected_str,
    )


class ValProtocolSession:
    """
    Manages a draft ValProtocol across GLOBAL (full-frame preprocessing, global threshold),
    CONTOUR, and OCR sub-modes for each ROI without Qt dependencies.
    """

    def __init__(
        self,
        ref_context: RefContext,
        multi_roi: MultiROI | None = None,
        val_protocol: ValProtocol | None = None,
        ref_context_path: str = "",
        multi_roi_path: str | None = None,
    ):
        if ref_context is None or ref_context.bgr_img is None or ref_context.center is None:
            raise ValueError("Valid RefContext with center is required for ValProtocolSession")

        self._ref_context = ref_context
        self._multi_roi = multi_roi
        self._sub_mode: ProtocolSubMode = ProtocolSubMode.GLOBAL
        self._selected_roi_name: str | None = None

        # Sub-mode working draft state (CONTOUR / OCR)
        self._sub_raw_patch: np.ndarray | None = None
        self._sub_preprocessed_patch: np.ndarray | None = None
        self._sub_bin_patch: np.ndarray | None = None
        self._sub_steps: list[PreprocessStep] = []

        # CONTOUR sub-mode draft params
        self._sub_cont_bin_threshold: int | None = None
        self._sub_min_roi_contour_len: int | None = None
        self._sub_contour_match_threshold: float | None = None
        self._sub_contour: np.ndarray | None = None

        # OCR sub-mode draft params
        self._sub_ocr_bin_threshold: int | None = None
        self._sub_ocr_expected_str: str = ""

        # Initialize draft ValProtocol
        if val_protocol is not None:
            self._draft = ValProtocol(
                ref_context_path=val_protocol.ref_context_path or ref_context_path,
                multi_roi_path=val_protocol.multi_roi_path if multi_roi is not None else None,
                preprocess_steps=_clone_steps(val_protocol.preprocess_steps),
                ext_contour_match_threshold=val_protocol.ext_contour_match_threshold,
            )
        else:
            self._draft = ValProtocol(
                ref_context_path=ref_context_path,
                multi_roi_path=multi_roi_path if multi_roi is not None else None,
                ext_contour_match_threshold=getattr(c, "EXT_CONTOUR_MATCH_THRESHOLD", 0.1),
            )

        # Synchronize roi_rules strictly with current MultiROI keys
        if self._multi_roi is not None and self._multi_roi.rois:
            for roi_name in self._multi_roi.rois.keys():
                existing = val_protocol.get_rule(roi_name) if val_protocol is not None else None
                self._draft.set_rule(
                    roi_name,
                    _clone_rule(existing) if existing is not None else ROIValRule(),
                )
            self._selected_roi_name = next(iter(self._multi_roi.rois.keys()))

        self._preprocessed_full_img: np.ndarray = self._ref_context.bgr_img.copy()
        self._rebuild_full_preview()

    # ------------------------------------------------------------------
    # State Properties & UI Guards
    # ------------------------------------------------------------------
    @property
    def ref_context(self) -> RefContext:
        return self._ref_context

    @property
    def multi_roi(self) -> MultiROI | None:
        return self._multi_roi

    @property
    def has_rois(self) -> bool:
        return self._multi_roi is not None and len(self._multi_roi.rois) > 0

    @property
    def val_protocol(self) -> ValProtocol:
        return self._draft

    @property
    def sub_mode(self) -> ProtocolSubMode:
        return self._sub_mode

    @property
    def is_global_mode(self) -> bool:
        return self._sub_mode == ProtocolSubMode.GLOBAL

    @property
    def is_contour_mode(self) -> bool:
        return self._sub_mode == ProtocolSubMode.CONTOUR

    @property
    def is_ocr_mode(self) -> bool:
        return self._sub_mode == ProtocolSubMode.OCR

    @property
    def selected_roi_name(self) -> str | None:
        return self._selected_roi_name

    @property
    def selected_rule(self) -> ROIValRule | None:
        if self._selected_roi_name is None:
            return None
        return self._draft.get_rule(self._selected_roi_name)

    @property
    def has_roi_selection(self) -> bool:
        return self.is_global_mode and self.has_rois and self._selected_roi_name is not None

    # Previews
    @property
    def global_preprocessed_img(self) -> np.ndarray:
        return self._preprocessed_full_img

    @property
    def submode_preprocessed_patch(self) -> np.ndarray | None:
        return self._sub_preprocessed_patch

    @property
    def submode_bin_patch(self) -> np.ndarray | None:
        return self._sub_bin_patch

    @property
    def submode_contour(self) -> np.ndarray | None:
        return self._sub_contour

    @property
    def submode_steps(self) -> list[PreprocessStep]:
        return self._sub_steps

    # Validation Guards
    @property
    def can_confirm_submode(self) -> bool:
        if self._sub_mode == ProtocolSubMode.CONTOUR:
            return (
                self._sub_contour is not None
                and self._sub_contour_match_threshold is not None
            )
        if self._sub_mode == ProtocolSubMode.OCR:
            return bool(self._sub_ocr_expected_str and self._sub_ocr_expected_str.strip())
        return False

    @property
    def is_valid(self) -> bool:
        """
        True when protocol can be globally confirmed:
        - Must be in GLOBAL mode
        - ext_contour_match_threshold is set
        - If MultiROI is present, every ROI must have a configured rule (val_mode != NONE)
        """
        if not self.is_global_mode:
            return False
        if self._draft.ext_contour_match_threshold is None:
            return False
        if self.has_rois and self._multi_roi is not None:
            for roi_name in self._multi_roi.rois.keys():
                rule = self._draft.get_rule(roi_name)
                if rule is None or rule.val_mode == ROIValMode.NONE:
                    return False
        return True

    # ------------------------------------------------------------------
    # GLOBAL Mode: Threshold & ROI Selection
    # ------------------------------------------------------------------
    def set_ext_contour_match_threshold(self, threshold: float | None) -> None:
        self._ensure_global("set external contour match threshold")
        self._draft.ext_contour_match_threshold = (
            float(threshold) if threshold is not None else None
        )

    def select_roi(self, roi_name: str | None) -> None:
        self._ensure_global("select ROI")
        if roi_name is None:
            self._selected_roi_name = None
            return
        if not self.has_rois or self._multi_roi is None or roi_name not in self._multi_roi.rois:
            raise KeyError(f"ROI '{roi_name}' not found in MultiROI")
        self._selected_roi_name = roi_name

    # ------------------------------------------------------------------
    # GLOBAL Mode: Full-Frame Preprocessing Pipeline Management
    # ------------------------------------------------------------------
    def add_global_step(
        self,
        filter_type: PreprocessFilterType,
        params: dict[str, Any] | None = None,
        enabled: bool = True,
    ) -> PreprocessStep:
        self._ensure_global("add global preprocessing step")
        step = PreprocessStep(
            filter_type=filter_type,
            params=copy.deepcopy(params) if params is not None else {},
            enabled=bool(enabled),
        )
        self._draft.preprocess_steps.append(step)
        self._on_global_preprocessing_changed()
        return step

    def remove_global_step(self, index: int) -> None:
        self._ensure_global("remove global preprocessing step")
        self._validate_step_index(self._draft.preprocess_steps, index)
        self._draft.preprocess_steps.pop(index)
        self._on_global_preprocessing_changed()

    def move_global_step(self, from_index: int, to_index: int) -> None:
        self._ensure_global("move global preprocessing step")
        steps = self._draft.preprocess_steps
        self._validate_step_index(steps, from_index)
        self._validate_step_index(steps, to_index)
        if from_index == to_index:
            return
        step = steps.pop(from_index)
        steps.insert(to_index, step)
        self._on_global_preprocessing_changed()

    def update_global_step(
        self,
        index: int,
        params: dict[str, Any] | None = None,
        enabled: bool | None = None,
    ) -> PreprocessStep:
        self._ensure_global("update global preprocessing step")
        self._validate_step_index(self._draft.preprocess_steps, index)
        step = self._draft.preprocess_steps[index]
        if params is not None:
            step.params.update(copy.deepcopy(params))
        if enabled is not None:
            step.enabled = bool(enabled)
        self._on_global_preprocessing_changed()
        return step

    # ------------------------------------------------------------------
    # Sub-Mode: Local ROI Preprocessing Pipeline Management
    # ------------------------------------------------------------------
    def add_submode_step(
        self,
        filter_type: PreprocessFilterType,
        params: dict[str, Any] | None = None,
        enabled: bool = True,
    ) -> PreprocessStep:
        self._ensure_in_submode("add ROI preprocessing step")
        step = PreprocessStep(
            filter_type=filter_type,
            params=copy.deepcopy(params) if params is not None else {},
            enabled=bool(enabled),
        )
        self._sub_steps.append(step)
        self._rebuild_submode_preview()
        return step

    def remove_submode_step(self, index: int) -> None:
        self._ensure_in_submode("remove ROI preprocessing step")
        self._validate_step_index(self._sub_steps, index)
        self._sub_steps.pop(index)
        self._rebuild_submode_preview()

    def move_submode_step(self, from_index: int, to_index: int) -> None:
        self._ensure_in_submode("move ROI preprocessing step")
        self._validate_step_index(self._sub_steps, from_index)
        self._validate_step_index(self._sub_steps, to_index)
        if from_index == to_index:
            return
        step = self._sub_steps.pop(from_index)
        self._sub_steps.insert(to_index, step)
        self._rebuild_submode_preview()

    def update_submode_step(
        self,
        index: int,
        params: dict[str, Any] | None = None,
        enabled: bool | None = None,
    ) -> PreprocessStep:
        self._ensure_in_submode("update ROI preprocessing step")
        self._validate_step_index(self._sub_steps, index)
        step = self._sub_steps[index]
        if params is not None:
            step.params.update(copy.deepcopy(params))
        if enabled is not None:
            step.enabled = bool(enabled)
        self._rebuild_submode_preview()
        return step

    # ------------------------------------------------------------------
    # Sub-Mode: CONTOUR Edit
    # ------------------------------------------------------------------
    def start_contour_edit(self) -> None:
        self._ensure_global("start ContourEdit")
        roi, rule = self._require_selected_roi_and_rule()

        patch = roi.extract(self._preprocessed_full_img, self._ref_context.center, delta_angle=0.0)
        if patch is None:
            raise RuntimeError("Failed to extract ROI patch for ContourEdit")

        self._sub_raw_patch = patch
        self._sub_steps = _clone_steps(rule.preprocess_steps)
        self._sub_cont_bin_threshold = (
            rule.cont_bin_threshold
            if rule.cont_bin_threshold is not None
            else getattr(c, "ROI_CONT_BIN_THRESHOLD", 128)
        )
        self._sub_min_roi_contour_len = (
            rule.min_roi_contour_len
            if rule.min_roi_contour_len is not None
            else getattr(c, "ROI_MIN_CONTOUR_LEN", 30)
        )
        self._sub_contour_match_threshold = (
            rule.contour_match_threshold
            if rule.contour_match_threshold is not None
            else getattr(c, "ROI_CONTOUR_MATCH_THRESHOLD", 0.1)
        )
        self._sub_mode = ProtocolSubMode.CONTOUR
        self._rebuild_submode_preview()

    def update_contour_params(
        self,
        cont_bin_threshold: int | None = None,
        min_roi_contour_len: int | None = None,
        contour_match_threshold: float | None = None,
    ) -> None:
        if self._sub_mode != ProtocolSubMode.CONTOUR:
            raise RuntimeError("Not in CONTOUR edit mode")

        if cont_bin_threshold is not None:
            self._sub_cont_bin_threshold = int(cont_bin_threshold)
        if min_roi_contour_len is not None:
            self._sub_min_roi_contour_len = int(min_roi_contour_len)
        if contour_match_threshold is not None:
            self._sub_contour_match_threshold = float(contour_match_threshold)

        self._rebuild_submode_preview()

    def confirm_contour_edit(self) -> ROIValRule:
        if self._sub_mode != ProtocolSubMode.CONTOUR:
            raise RuntimeError("Not in CONTOUR edit mode")
        if not self.can_confirm_submode or self._sub_contour is None:
            raise RuntimeError("Cannot confirm ContourEdit without valid contour and threshold")

        _, rule = self._require_selected_roi_and_rule()
        rule.val_mode = ROIValMode.CONTOUR
        rule.preprocess_steps = _clone_steps(self._sub_steps)
        rule.cont_bin_threshold = self._sub_cont_bin_threshold
        rule.min_roi_contour_len = self._sub_min_roi_contour_len
        rule.contour_match_threshold = self._sub_contour_match_threshold
        rule.main_contour = self._sub_contour.copy()
        rule.OCR_expected_str = None

        self._exit_submode()
        return rule

    # ------------------------------------------------------------------
    # Sub-Mode: OCR Edit
    # ------------------------------------------------------------------
    def start_ocr_edit(self) -> None:
        self._ensure_global("start OCREdit")
        roi, rule = self._require_selected_roi_and_rule()

        patch = roi.extract(self._preprocessed_full_img, self._ref_context.center, delta_angle=0.0)
        if patch is None:
            raise RuntimeError("Failed to extract ROI patch for OCREdit")

        self._sub_raw_patch = patch
        self._sub_steps = _clone_steps(rule.preprocess_steps)
        self._sub_ocr_bin_threshold = (
            rule.ocr_bin_threshold
            if rule.ocr_bin_threshold is not None
            else getattr(c, "ROI_OCR_BIN_THRESHOLD", 128)
        )
        self._sub_ocr_expected_str = rule.OCR_expected_str or ""
        self._sub_mode = ProtocolSubMode.OCR
        self._rebuild_submode_preview()

    def update_ocr_params(
        self,
        ocr_bin_threshold: int | None = None,
        expected_str: str | None = None,
    ) -> None:
        if self._sub_mode != ProtocolSubMode.OCR:
            raise RuntimeError("Not in OCR edit mode")

        if ocr_bin_threshold is not None:
            self._sub_ocr_bin_threshold = int(ocr_bin_threshold)
        if expected_str is not None:
            self._sub_ocr_expected_str = str(expected_str)

        self._rebuild_submode_preview()

    def confirm_ocr_edit(self) -> ROIValRule:
        if self._sub_mode != ProtocolSubMode.OCR:
            raise RuntimeError("Not in OCR edit mode")
        if not self.can_confirm_submode:
            raise RuntimeError("Cannot confirm OCREdit with empty expected string")

        _, rule = self._require_selected_roi_and_rule()
        rule.val_mode = ROIValMode.OCR
        rule.preprocess_steps = _clone_steps(self._sub_steps)
        rule.ocr_bin_threshold = self._sub_ocr_bin_threshold
        rule.OCR_expected_str = self._sub_ocr_expected_str.strip()
        rule.main_contour = None
        rule.contour_match_threshold = None

        self._exit_submode()
        return rule

    def cancel_submode_edit(self) -> None:
        """
        Cancels CONTOUR or OCR sub-mode edit:
        Resets selected ROI validation rule to NONE and returns to GLOBAL.
        """
        if self._sub_mode == ProtocolSubMode.GLOBAL:
            return

        if self._selected_roi_name is not None:
            self._draft.set_rule(self._selected_roi_name, ROIValRule(val_mode=ROIValMode.NONE))

        self._exit_submode()

    # ------------------------------------------------------------------
    # Final Commit
    # ------------------------------------------------------------------
    def to_val_protocol(self) -> ValProtocol:
        """Return an independent copy of the draft ValProtocol ready to commit."""
        if not self.is_valid:
            raise RuntimeError(
                "Cannot commit ValProtocol (must be in GLOBAL mode, have global threshold set, "
                "and every ROI must have CONTOUR or OCR mode confirmed)"
            )

        cloned_rules = {
            name: _clone_rule(rule) for name, rule in self._draft.roi_rules.items()
        }
        return ValProtocol(
            ref_context_path=self._draft.ref_context_path,
            multi_roi_path=self._draft.multi_roi_path,
            preprocess_steps=_clone_steps(self._draft.preprocess_steps),
            ext_contour_match_threshold=self._draft.ext_contour_match_threshold,
            roi_rules=cloned_rules,
        )

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------
    def _ensure_global(self, action: str) -> None:
        if self._sub_mode != ProtocolSubMode.GLOBAL:
            raise RuntimeError(
                f"Cannot {action} while in {self._sub_mode.name} sub-mode. "
                "Confirm or cancel sub-mode first."
            )

    def _ensure_in_submode(self, action: str) -> None:
        if self._sub_mode == ProtocolSubMode.GLOBAL:
            raise RuntimeError(f"Cannot {action} while in GLOBAL mode.")

    def _validate_step_index(self, steps: list[PreprocessStep], index: int) -> None:
        if not (0 <= index < len(steps)):
            raise IndexError(f"Preprocessing step index {index} out of range (0..{len(steps) - 1})")

    def _require_selected_roi_and_rule(self):
        if not self.has_rois or self._multi_roi is None or self._selected_roi_name is None:
            raise RuntimeError("Select a SingleROI before entering sub-mode")
        roi = self._multi_roi.get(self._selected_roi_name)
        rule = self._draft.get_rule(self._selected_roi_name)
        if roi is None or rule is None:
            raise KeyError(f"Selected ROI '{self._selected_roi_name}' not found")
        return roi, rule

    def _on_global_preprocessing_changed(self) -> None:
        self._rebuild_full_preview()
        # Changing full-frame preprocessing invalidates previously configured ROI rules
        for roi_name in list(self._draft.roi_rules.keys()):
            self._draft.set_rule(roi_name, ROIValRule(val_mode=ROIValMode.NONE))

    def _rebuild_full_preview(self) -> None:
        self._preprocessed_full_img = apply_preprocessing(
            self._ref_context.bgr_img,
            self._draft.preprocess_steps,
        )

    def _rebuild_submode_preview(self) -> None:
        if self._sub_raw_patch is None:
            return

        self._sub_preprocessed_patch = apply_preprocessing(
            self._sub_raw_patch,
            self._sub_steps,
        )

        if self._sub_mode == ProtocolSubMode.CONTOUR:
            bin_img, ext_contour, _ = extract_build_context_objects(
                bgr_img=self._sub_preprocessed_patch,
                bin_threshold=self._sub_cont_bin_threshold,
                min_ext_contour_length=self._sub_min_roi_contour_len,
            )
            self._sub_bin_patch = bin_img
            self._sub_contour = ext_contour

        elif self._sub_mode == ProtocolSubMode.OCR:
            gray = (
                self._sub_preprocessed_patch
                if self._sub_preprocessed_patch.ndim == 2
                else cv2.cvtColor(self._sub_preprocessed_patch, cv2.COLOR_BGR2GRAY)
            )
            _, bin_img = cv2.threshold(gray, self._sub_ocr_bin_threshold, 255, cv2.THRESH_BINARY)
            self._sub_bin_patch = bin_img
            self._sub_contour = None

    def _exit_submode(self) -> None:
        self._sub_raw_patch = None
        self._sub_preprocessed_patch = None
        self._sub_bin_patch = None
        self._sub_steps = []
        self._sub_cont_bin_threshold = None
        self._sub_min_roi_contour_len = None
        self._sub_contour_match_threshold = None
        self._sub_contour = None
        self._sub_ocr_bin_threshold = None
        self._sub_ocr_expected_str = ""
        self._sub_mode = ProtocolSubMode.GLOBAL
