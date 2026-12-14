from models.img_context import RefContext
from models.roi import MultiROI, SingleROI

def _clone_single_roi(roi: SingleROI, new_name: str | None = None) -> SingleROI:
    return SingleROI(
        name=new_name if new_name is not None else roi.name,
        offset=(float(roi.offset[0]), float(roi.offset[1])),
        width=float(roi.width),
        height=float(roi.height),
        rotation_angle=float(roi.rotation_angle),
    )

class MultiROISession:
    """
    Manages a draft MultiROI for spatial placement and collection operations
    (add, copy, delete, select, geometry updates).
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
        self._selected_name: str | None = None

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
    def selected_name(self) -> str | None:
        return self._selected_name

    @property
    def selected_roi(self) -> SingleROI | None:
        if self._selected_name is None:
            return None
        return self._draft.get(self._selected_name)

    @property
    def has_selection(self) -> bool:
        return self.selected_roi is not None

    @property
    def is_valid(self) -> bool:
        """True when at least 1 SingleROI is placed in the draft MultiROI."""
        return len(self._draft.rois) > 0

    # ------------------------------------------------------------------
    # MultiROI Collection Operations
    # ------------------------------------------------------------------
    def select_roi(self, name: str | None) -> None:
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
        roi_name = name if name is not None else self._generate_unique_name("ROI")
        roi = SingleROI(
            name=roi_name,
            offset=(float(offset[0]), float(offset[1])),
            width=float(width),
            height=float(height),
            rotation_angle=float(rotation_angle),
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
        src_name = source_name if source_name is not None else self._selected_name
        if src_name is None or src_name not in self._draft.rois:
            raise KeyError("No valid source ROI selected to copy")

        src = self._draft.rois[src_name]
        target_name = (
            new_name if new_name is not None else self._generate_unique_name(f"{src.name}_copy")
        )
        cloned = _clone_single_roi(src, new_name=target_name)
        cloned.offset = (
            float(src.offset[0] + shift[0]),
            float(src.offset[1] + shift[1]),
        )

        self._draft.add(cloned, replace=False)
        self._selected_name = target_name
        return cloned

    def delete_roi(self, name: str | None = None) -> None:
        target_name = name if name is not None else self._selected_name
        if target_name is None or target_name not in self._draft.rois:
            return

        self._draft.remove(target_name)
        if self._selected_name == target_name:
            self._selected_name = (
                next(reversed(self._draft.rois.keys())) if self._draft.rois else None
            )

    # ------------------------------------------------------------------
    # SingleROI Geometry Operations
    # ------------------------------------------------------------------
    def update_geometry(
        self,
        name: str | None = None,
        offset: tuple[float, float] | None = None,
        width: float | None = None,
        height: float | None = None,
        rotation_angle: float | None = None,
    ) -> SingleROI:
        target_name = name if name is not None else self._selected_name
        if target_name is None or target_name not in self._draft.rois:
            raise KeyError("No valid ROI selected for geometry update")

        roi = self._draft.rois[target_name]

        if offset is not None:
            roi.offset = (float(offset[0]), float(offset[1]))
        if width is not None:
            roi.width = float(width)
        if height is not None:
            roi.height = float(height)
        if rotation_angle is not None:
            roi.rotation_angle = float(rotation_angle)

        return roi

    # ------------------------------------------------------------------
    # Final Commit
    # ------------------------------------------------------------------
    def to_multi_roi(self) -> MultiROI:
        """Return an independent copy of the draft MultiROI ready to commit."""
        if not self.is_valid:
            raise RuntimeError("Cannot commit empty MultiROI (at least 1 ROI is required)")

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
    def _generate_unique_name(self, base: str) -> str:
        idx = 1
        while f"{base}_{idx}" in self._draft.rois:
            idx += 1
        return f"{base}_{idx}"
