import copy
import numpy as np

import constants as c
from models.img_context import RefContext


class RefContextSession:
    """
    Holds a frozen frame and rebuilds a draft RefContext whenever params or frame change.
    Pure state/computation object without UI or rendering dependencies.
    """

    def __init__(
        self,
        frame: np.ndarray,
        bin_threshold: int | None = None,
        min_ext_contour_len: int | None = None,
    ):
        if frame is None or frame.size == 0:
            raise ValueError("RefContextSession frame is empty")

        self._frame: np.ndarray = frame.copy()
        self.bin_threshold: int = (
            int(bin_threshold)
            if bin_threshold is not None
            else c.REF_CONTEXT_BIN_THRESHOLD
        )
        self.min_ext_contour_len: int = (
            int(min_ext_contour_len)
            if min_ext_contour_len is not None
            else c.REF_CONTEXT_MIN_CONTOUR_LEN
        )
        self._context: RefContext | None = None
        self.rebuild()

    @classmethod
    def from_ref_context(cls, ref_context: RefContext) -> "RefContextSession":
        """Create an editing session pre-populated from an existing RefContext."""
        if ref_context is None or ref_context.bgr_img is None:
            raise ValueError("RefContext has no image to edit")
        return cls(
            frame=ref_context.bgr_img,
            bin_threshold=ref_context.bin_threshold,
            min_ext_contour_len=ref_context.min_ext_contour_len,
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def frame(self) -> np.ndarray:
        return self._frame

    @property
    def context(self) -> RefContext | None:
        return self._context

    @property
    def is_valid(self) -> bool:
        """True if a valid external contour and center were found."""
        return (
            self._context is not None
            and self._context.ext_contour is not None
            and self._context.center is not None
        )

    # ------------------------------------------------------------------
    # Mutations
    # ------------------------------------------------------------------
    def set_params(self, bin_threshold: int, min_ext_contour_len: int) -> bool:
        """
        Update binarization/contour params and rebuild the draft context.
        Returns True if params actually changed.
        """
        bt = int(bin_threshold)
        ml = int(min_ext_contour_len)
        if bt == self.bin_threshold and ml == self.min_ext_contour_len:
            return False

        self.bin_threshold = bt
        self.min_ext_contour_len = ml
        self.rebuild()
        return True

    def update_frame(self, new_frame: np.ndarray) -> None:
        """Replace the frozen frame with a new frame and rebuild with current params."""
        if new_frame is None or new_frame.size == 0:
            raise ValueError("RefContextSession new_frame is empty")

        self._frame = new_frame.copy()
        self.rebuild()

    def rebuild(self) -> RefContext:
        """
        Rebuild draft RefContext from the frozen frame and current params.
        If contour extraction raises an error, contour/center stay None while
        preserving whatever partial state (e.g. bin_img) was built so preview still works.
        """
        ctx = RefContext(
            bgr_img=self._frame.copy(),
            bin_threshold=self.bin_threshold,
            min_ext_contour_len=self.min_ext_contour_len,
        )
        self._context = ctx
        ctx.build()
        return ctx

    def to_ref_context(self) -> RefContext:
        """Return an independent copy of the built RefContext ready to commit."""
        if not self.is_valid or self._context is None:
            raise RuntimeError("Cannot commit invalid RefContext (contour not found)")

        return RefContext(
            bgr_img=self._context.bgr_img.copy(),
            bin_threshold=self._context.bin_threshold,
            min_ext_contour_len=self._context.min_ext_contour_len,
            bin_img=self._context.bin_img.copy() if self._context.bin_img is not None else None,
            ext_contour=self._context.ext_contour.copy(),
            center=copy.deepcopy(self._context.center),
        )
