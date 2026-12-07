from PySide6.QtCore import QObject, Signal

from ..models.img_context import RefContext
from ..models.roi import MultiROI
from ..models.val_protocol import ValProtocol
from ..models.val_result import ValResult

class AppContext(QObject):


    ref_context_changed = Signal(object)       # RefContext | None
    multi_roi_changed = Signal(object)         # MultiROI | None
    val_protocol = Signal(object)              # ValProtocol | None
    val_result = Signal(object)                # ValResult | None

    ref_context_path_changed = Signal(object)  # str | None
    multi_roi_path_changed = Signal(object)    # str | None
    val_protocol_path_changed = Signal(object) # str | None

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ref_context: RefContext | None = None
        self._multi_roi: MultiROI | None = None
        self._val_protocol: ValProtocol | None = None
        self._val_result: ValResult | None = None

        self._ref_context_path: str | None = None
        self._multi_roi_path: str | None = None
        self._val_protocol_path: str | None = None

    # ------------------------------------------------------------------
    # Properties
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
    # Setters
    # ------------------------------------------------------------------
    def set_ref_context(self, ctx: RefContext | None) -> None:
        self._ref_context = ctx
        if ctx is None:
            self.set_multi_roi(None)
            self.set_ref_context_path(None)
        self.ref_context_changed.emit(ctx)

    def set_multi_roi(self, mr: MultiROI | None) -> None:
        self._multi_roi = mr
        if mr is None:
            self.set_multi_roi_path(None)
        self.multi_roi_changed.emit(mr)

    def set_ref_context_path(self, p: str | None) -> None:
        self._ref_context_path = p
        self.ref_context_path_changed.emit(p)

    def set_multi_roi_path(self, p: str | None) -> None:
        self._multi_roi_path = p
        self.multi_roi_path_changed.emit(p)

    def set_val_protocol_path(self, p: str | None) -> None:
        self._val_protocol_path = p
        self.val_protocol_path_changed.emit(p)