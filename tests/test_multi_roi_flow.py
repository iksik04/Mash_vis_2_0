import numpy as np
import pytest

from core.app_context import AppContext, EditTarget
from models.img_context import RefContext
from models.roi import MultiROI, ROIValMode, SingleROI
from core.sessions.multi_roi_session import MultiROISession, ROISubMode


def make_ref_context() -> RefContext:
    img = np.full((300, 300, 3), 20, dtype=np.uint8)
    # Внешний контур детали (200x200)
    img[50:250, 50:250] = 180
    # Внутренний контрастный элемент для ROI_1 (квадрат 40x40 в центре)
    img[130:170, 130:170] = 250
    ctx = RefContext(bgr_img=img, bin_threshold=100, min_ext_contour_len=400)
    ctx.build()
    return ctx


def test_multi_roi_submodes_and_validation_lifecycle():
    app = AppContext()
    ref_ctx = make_ref_context()
    app.set_ref_context(ref_ctx, path="refs/detail.json")

    # Старт сессии редактирования MultiROI
    app.set_edit_target(EditTarget.MULTI_ROI)
    session = MultiROISession(ref_context=app.ref_context, ref_context_path=app.ref_context_path)

    assert session.is_global_mode is True
    assert session.has_selection is False
    assert session.is_valid is False  # пустой MultiROI нельзя подтвердить

    # 1. Добавляем ROI_1 в центр эталона -> GLOBAL=True (has_selection=True)
    roi1 = session.add_roi(name="ROI_1", offset=(0.0, 0.0), width=80.0, height=80.0)
    assert session.has_selection is True
    assert roi1.val_mode == ROIValMode.NONE
    assert session.is_valid is False  # val_mode ещё NONE

    # 2. Переходим в ContourEdit -> настраиваем и подтверждаем
    session.start_contour_edit()
    assert session.is_contour_mode is True
    assert session.submode_patch_bgr is not None

    session.update_contour_params(cont_bin_threshold=210, min_roi_contour_len=80)
    assert session.can_confirm_submode is True

    session.confirm_contour_edit()
    assert session.is_global_mode is True
    assert roi1.val_mode == ROIValMode.CONTOUR
    assert roi1.main_contour is not None
    assert session.is_valid is True  # теперь 1 ROI и у него есть val_mode

    # 3. Сдвигаем ROI_1 в режиме GLOBAL -> val_mode сбрасывается в NONE
    session.update_geometry(name="ROI_1", offset=(5.0, 0.0))
    assert roi1.val_mode == ROIValMode.NONE
    assert roi1.main_contour is None
    assert session.is_valid is False

    # Снова подтверждаем контур для ROI_1
    session.start_contour_edit()
    session.update_contour_params(cont_bin_threshold=210, min_roi_contour_len=80)
    session.confirm_contour_edit()
    assert roi1.val_mode == ROIValMode.CONTOUR

    # 4. Копируем ROI_1 -> ROI_2 и настраиваем для неё OCR
    roi2 = session.copy_roi(source_name="ROI_1", new_name="ROI_2", shift=(40.0, 40.0))
    assert session.selected_name == "ROI_2"
    assert roi2.val_mode == ROIValMode.NONE
    assert session.is_valid is False  # у ROI_2 ещё не задан режим

    session.start_ocr_edit()
    assert session.is_ocr_mode is True
    session.update_ocr_params(ocr_bin_threshold=150, expected_str="AB123")
    assert session.can_confirm_submode is True
    session.confirm_ocr_edit()

    assert session.is_global_mode is True
    assert roi2.val_mode == ROIValMode.OCR
    assert roi2.OCR_expected_str == "AB123"
    assert session.is_valid is True

    # 5. Проверяем отмену валидации через Edit -> Cancel
    session.start_ocr_edit()
    session.cancel_submode_edit()
    assert session.is_global_mode is True
    assert roi2.val_mode == ROIValMode.NONE
    assert session.is_valid is False

    # Возвращаем OCR для ROI_2 и делаем глобальный Confirm в AppContext
    session.start_ocr_edit()
    session.update_ocr_params(ocr_bin_threshold=150, expected_str="AB123")
    session.confirm_ocr_edit()

    final_multi_roi = session.to_multi_roi()
    app.set_edit_target(EditTarget.NONE)
    app.set_multi_roi(final_multi_roi, path=None)

    assert app.ROIS is True
    assert len(app.multi_roi.rois) == 2


def test_load_multi_roi_bundle_without_prior_refc():
    app = AppContext()
    assert app.REFC is False
    assert app.can_load_multi_roi is True

    ref_ctx = make_ref_context()
    m_roi = MultiROI(ref_context_path="refs/detail.json")
    m_roi.add(SingleROI(name="R1", offset=(0, 0), width=50, height=50, val_mode=ROIValMode.OCR, OCR_expected_str="OK"))

    app.load_multi_roi_bundle(
        ref_context=ref_ctx,
        multi_roi=m_roi,
        ref_context_path="refs/detail.json",
        multi_roi_path="rois/detail_rois.json",
    )

    assert app.REFC is True
    assert app.ROIS is True
    assert app.ref_context_path == "refs/detail.json"
    assert app.multi_roi_path == "rois/detail_rois.json"
