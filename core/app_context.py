from PySide6.QtCore import QObject, Signal
from enum import Enum, auto

from models.img_context import RefContext
from models.roi import MultiROI
from models.val_protocol import ValProtocol
from models.val_result import ValResult

class AppMode(Enum):
    SETUP = auto()
    VALIDATION = auto()

class EditTarget(Enum):
    NONE = auto()
    REF_CONTEXT = auto()
    MULTI_ROI = auto()
    VAL_PROTOCOL = auto()

class StateConflictError(RuntimeError):
    """Error invariant states AppContext."""

class AppContext(QObject):
    mode_changed = Signal(object)              # AppMode
    edit_target_changed = Signal(object)       # EditTarget

    ref_context_changed = Signal(object)       # RefContext | None
    multi_roi_changed = Signal(object)         # MultiROI | None
    val_protocol_changed = Signal(object)      # ValProtocol | None
    val_result_changed = Signal(object)        # ValResult | None

    ref_context_path_changed = Signal(object)  # str | None
    multi_roi_path_changed = Signal(object)    # str | None
    val_protocol_path_changed = Signal(object) # str | None

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mode: AppMode = AppMode.SETUP
        self._edit_target: EditTarget = EditTarget.NONE

        self._ref_context: RefContext | None = None
        self._multi_roi: MultiROI | None = None
        self._val_protocol: ValProtocol | None = None
        self._val_result: ValResult | None = None

        self._ref_context_path: str | None = None
        self._multi_roi_path: str | None = None
        self._val_protocol_path: str | None = None

    # ------------------------------------------------------------------
    # Mode & EditTarget Properties
    # ------------------------------------------------------------------
    @property
    def mode(self) -> AppMode:
        return self._mode

    @property
    def is_setup(self) -> bool:
        return self._mode == AppMode.SETUP
    
    @property
    def is_validation(self) -> bool:
        return self._mode == AppMode.VALIDATION

    @property
    def edit_target(self) -> EditTarget:
        return self._edit_target

    @property
    def is_editing(self) -> bool:
        return self._edit_target != EditTarget.NONE

    @property
    def is_editing_ref_context(self) -> bool:
        return self._edit_target == EditTarget.REF_CONTEXT
    
    @property
    def is_editing_multi_roi(self) -> bool:
        return self._edit_target == EditTarget.MULTI_ROI

    @property
    def is_editing_val_protocol(self) -> bool:
        return self._edit_target == EditTarget.VAL_PROTOCOL

    # ------------------------------------------------------------------
    # Entity Presence Flags
    # ------------------------------------------------------------------
    @property
    def REFC(self) -> bool:
        return self._ref_context is not None

    @property
    def ROIS(self) -> bool:
        return self._multi_roi is not None

    @property
    def VPROT(self) -> bool:
        return self._val_protocol is not None

    @property
    def RES(self) -> bool:
        return self._val_result is not None

    # ------------------------------------------------------------------
    # Entity & Path Getters
    # ------------------------------------------------------------------
    @property
    def ref_context(self) -> RefContext | None:
        return self._ref_context

    @property
    def multi_roi(self) -> MultiROI | None:
        return self._multi_roi

    @property
    def val_protocol(self) -> ValProtocol | None:
        return self._val_protocol

    @property
    def val_result(self) -> ValResult | None:
        return self._val_result

    @property
    def ref_context_path(self) -> str | None:
        return self._ref_context_path

    @property
    def multi_roi_path(self) -> str | None:
        return self._multi_roi_path

    @property
    def val_protocol_path(self) -> str | None:
        return self._val_protocol_path

    # ------------------------------------------------------------------
    # UI Action Guards (для кнопок интерфейса)
    # ------------------------------------------------------------------
    @property
    def can_load_ref_context(self) -> bool:
        return self.is_setup and not self.is_editing

    @property
    def can_edit_ref_context(self) -> bool:
        return self.is_setup and not self.is_editing

    @property
    def can_load_multi_roi(self) -> bool:
        return self.is_setup and not self.is_editing

    @property
    def can_edit_multi_roi(self) -> bool:
        return self.is_setup and not self.is_editing and self.REFC

    @property
    def can_load_val_protocol(self) -> bool:
        return self.is_setup and not self.is_editing

    @property
    def can_edit_val_protocol(self) -> bool:
        return self.is_setup and not self.is_editing and self.REFC and self.ROIS

    @property
    def can_save_ref_context(self) -> bool:
        return self.is_setup and not self.is_editing and self.REFC

    @property
    def can_save_rois(self) -> bool:
        return (
            self.is_setup
            and not self.is_editing
            and self.REFC
            and self.ROIS
            and bool(self._ref_context_path)
        )

    @property
    def can_save_protocol(self) -> bool:
        return (
            self.is_setup
            and not self.is_editing
            and self.REFC
            and self.ROIS
            and self.VPROT
            and bool(self._ref_context_path)
            and bool(self._multi_roi_path)
        )
    
    # ------------------------------------------------------------------
    # Mode & EditTarget Transitions
    # ------------------------------------------------------------------
    def set_mode(self, mode: AppMode) -> None:
        if mode == self._mode:
            return

        if mode == AppMode.VALIDATION:
            if self.is_editing:
                raise StateConflictError(
                    f"Cannot switch to VALIDATION while editing {self._edit_target.name}. "
                    "Confirm or cancel editing first."
                )
            if not (self.REFC and self.ROIS and self.VPROT):
                raise StateConflictError(
                    "Cannot switch to VALIDATION: REFC, ROIS, and VPROT must all be loaded."
                )

        self._set_edit_target_internal(EditTarget.NONE)
        self._mode = mode
        if mode == AppMode.SETUP:
            self._clear_val_result()

        self.mode_changed.emit(mode)

    def set_edit_target(self, target: EditTarget) -> None:
        if target == self._edit_target:
            return

        if target != EditTarget.NONE:
            if not self.is_setup:
                raise StateConflictError("Editing is only allowed in SETUP mode.")
            if self.is_editing:
                raise StateConflictError(
                    f"Already editing {self._edit_target.name}. Confirm or cancel first."
                )
            if target == EditTarget.MULTI_ROI and not self.REFC:
                raise StateConflictError("Cannot edit MultiROI without loaded RefContext.")
            if target == EditTarget.VAL_PROTOCOL and not (self.REFC and self.ROIS):
                raise StateConflictError("Cannot edit ValProtocol without RefContext and MultiROI.")

        self._set_edit_target_internal(target)

    # ------------------------------------------------------------------
    # Setters & Loaders
    # ------------------------------------------------------------------
    def set_ref_context(self, ref_context: RefContext | None, path: str | None = None) -> None:
        self._ensure_setup_for_mutation("RefContext")

        if ref_context is None:
            self._clear_val_result()
            self._clear_val_protocol()
            self._clear_multi_roi()
            self._set_ref_context_internal(None, None)
            return

        if not isinstance(ref_context, RefContext):
            raise TypeError("Expected RefContext or None")

        self._clear_val_result()
        self._clear_val_protocol()
        self._clear_multi_roi()
        self._set_ref_context_internal(ref_context, path)

    def set_ref_context_path(self, path: str | None) -> None:
        if path == self._ref_context_path:
            return
        if path is not None and not self.REFC:
            raise StateConflictError("Cannot set ref_context_path without loaded RefContext.")
        self._ref_context_path = path
        self.ref_context_path_changed.emit(path)

    def set_multi_roi(self, multi_roi: MultiROI | None, path: str | None = None) -> None:
        self._ensure_setup_for_mutation("MultiROI")

        if multi_roi is None:
            self._clear_val_result()
            self._clear_val_protocol()
            self._set_multi_roi_internal(None, None)
            return

        if not isinstance(multi_roi, MultiROI):
            raise TypeError("Expected MultiROI or None")

        if not self.REFC:
            raise StateConflictError("Cannot set MultiROI without loaded RefContext (REFC=False).")

        self._clear_val_result()
        self._clear_val_protocol()
        self._set_multi_roi_internal(multi_roi, path)

    def set_multi_roi_path(self, path: str | None) -> None:
        if path == self._multi_roi_path:
            return
        if path is not None and not self.ROIS:
            raise StateConflictError("Cannot set multi_roi_path without loaded MultiROI.")
        self._multi_roi_path = path
        self.multi_roi_path_changed.emit(path)

    def set_val_protocol(self, val_protocol: ValProtocol | None, path: str | None = None) -> None:
        self._ensure_setup_for_mutation("ValProtocol")

        if val_protocol is None:
            self._clear_val_result()
            self._clear_val_protocol()
            return

        if not isinstance(val_protocol, ValProtocol):
            raise TypeError("Expected ValProtocol or None")

        if not (self.REFC and self.ROIS):
            raise StateConflictError(
                "Cannot set ValProtocol without both RefContext and MultiROI."
            )

        self._clear_val_result()
        self._set_val_protocol_internal(val_protocol, path)

    def set_val_protocol_path(self, path: str | None) -> None:
        if path == self._val_protocol_path:
            return
        if path is not None and not self.VPROT:
            raise StateConflictError("Cannot set val_protocol_path without loaded ValProtocol.")
        self._val_protocol_path = path
        self.val_protocol_path_changed.emit(path)

    def set_val_result(self, val_result: ValResult | None) -> None:
        if val_result is None:
            self._clear_val_result()
            return
        if not isinstance(val_result, ValResult):
            raise TypeError("Expected ValResult or None")
        if not self.is_validation:
            raise StateConflictError("ValResult can only be set in VALIDATION mode.")
        if not (self.REFC and self.ROIS and self.VPROT):
            raise StateConflictError("Cannot set ValResult when protocol state is incomplete.")
        self._val_result = val_result
        self.val_result_changed.emit(val_result)

    def load_protocol_bundle(
                        self,
                        ref_context: RefContext,
                        multi_roi: MultiROI,
                        val_protocol: ValProtocol,
                        ref_context_path: str | None = None,
                        multi_roi_path: str | None = None,
                        val_protocol_path: str | None = None,
                        ) -> None:
        """Bundle load (REFC, ROIS, VPROT)."""
        if not isinstance(ref_context, RefContext):
            raise TypeError("Expected RefContext")
        if not isinstance(multi_roi, MultiROI):
            raise TypeError("Expected MultiROI")
        if not isinstance(val_protocol, ValProtocol):
            raise TypeError("Expected ValProtocol")
        self._set_edit_target_internal(EditTarget.NONE)
        self._clear_val_result()
        self._set_ref_context_internal(ref_context, ref_context_path)
        self._set_multi_roi_internal(multi_roi, multi_roi_path)
        self._set_val_protocol_internal(val_protocol, val_protocol_path)

    def load_multi_roi_bundle(
        self,
        ref_context: RefContext,
        multi_roi: MultiROI,
        ref_context_path: str | None = None,
        multi_roi_path: str | None = None,
    ) -> None:
        """
        Atomically load MultiROI together with its linked RefContext (in SETUP mode).
        Cascadingly clears ValProtocol and ValResult.
        """
        self._ensure_setup_for_mutation("MultiROI bundle")
        if not isinstance(ref_context, RefContext):
            raise TypeError("Expected RefContext")
        if not isinstance(multi_roi, MultiROI):
            raise TypeError("Expected MultiROI")

        self._clear_val_result()
        self._clear_val_protocol()
        self._set_ref_context_internal(ref_context, ref_context_path)
        self._set_multi_roi_internal(multi_roi, multi_roi_path)


    def reset_all(self) -> None:
        """Reset all states into SETUP (F, F, F, F) and EditTarget.NONE."""
        self._set_edit_target_internal(EditTarget.NONE)
        self._clear_val_result()
        self._clear_val_protocol()
        self._clear_multi_roi()
        self._set_ref_context_internal(None, None)
        if self._mode != AppMode.SETUP:
            self._mode = AppMode.SETUP
            self.mode_changed.emit(self._mode)
    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _ensure_setup_for_mutation(self, entity_name: str) -> None:
        if self.is_validation:
            raise StateConflictError(
                f"Cannot modify {entity_name} individually while in VALIDATION mode. "
                "Switch to SETUP or use load_protocol_bundle()."
            )
        if self.is_editing:
            raise StateConflictError(
                f"Cannot modify {entity_name} directly while editing {self._edit_target.name}. "
                "Confirm or cancel editing first."
            )

    def _set_edit_target_internal(self, target: EditTarget) -> None:
        if self._edit_target != target:
            self._edit_target = target
            self.edit_target_changed.emit(target)

    def _set_ref_context_internal(self, ref_context: RefContext | None, path: str | None) -> None:
        if self._ref_context is not ref_context:
            self._ref_context = ref_context
            self.ref_context_changed.emit(ref_context)
        if self._ref_context_path != path:
            self._ref_context_path = path
            self.ref_context_path_changed.emit(path)

    def _set_multi_roi_internal(self, multi_roi: MultiROI | None, path: str | None) -> None:
        if self._multi_roi is not multi_roi:
            self._multi_roi = multi_roi
            self.multi_roi_changed.emit(multi_roi)
        if self._multi_roi_path != path:
            self._multi_roi_path = path
            self.multi_roi_path_changed.emit(path)

    def _set_val_protocol_internal(self, val_protocol: ValProtocol | None, path: str | None) -> None:
        if self._val_protocol is not val_protocol:
            self._val_protocol = val_protocol
            self.val_protocol_changed.emit(val_protocol)
        if self._val_protocol_path != path:
            self._val_protocol_path = path
            self.val_protocol_path_changed.emit(path)

    def _clear_multi_roi(self) -> None:
        self._set_multi_roi_internal(None, None)

    def _clear_val_protocol(self) -> None:
        self._set_val_protocol_internal(None, None)

    def _clear_val_result(self) -> None:
        if self._val_result is not None:
            self._val_result = None
            self.val_result_changed.emit(None)