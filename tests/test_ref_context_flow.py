import numpy as np
import pytest

from core.app_context import AppContext, EditTarget, StateConflictError
from models.img_context import RefContext
from models.roi import MultiROI
from core.sessions.ref_context_session import RefContextSession  # укажите ваш путь к модулю


def make_synthetic_frame(bg_val: int = 20, obj_val: int = 200, with_object: bool = True) -> np.ndarray:
    """Создает синтетический BGR-кадр 200x200 с белым квадратом 80x80 (периметр = 320 px)."""
    img = np.full((200, 200, 3), bg_val, dtype=np.uint8)
    if with_object:
        img[60:140, 60:140] = obj_val
    return img


def test_create_from_scratch_invalid_to_valid_and_confirm():
    app = AppContext()
    assert app.REFC is False
    assert app.can_edit_ref_context is True
    assert app.can_save_ref_context is False

    # 1. Нажимаем Edit при REFC=False на кадре со слабым контрастом (объект яркости 100)
    frame = make_synthetic_frame(bg_val=20, obj_val=100, with_object=True)
    app.set_edit_target(EditTarget.REF_CONTEXT)
    session = RefContextSession(frame, bin_threshold=150, min_ext_contour_len=200)

    # С порогом 150 объект яркости 100 не виден -> контур не найден, но bin_img для превью есть!
    assert session.is_valid is False
    assert session.context is not None
    assert session.context.bin_img is not None
    assert session.context.ext_contour is None

    # Попытка подтвердить невалидный черновик должна падать
    with pytest.raises(RuntimeError):
        session.to_ref_context()

    # Во время редактирования AppContext блокирует прямую перезапись и сохранение
    assert app.can_load_ref_context is False
    assert app.can_save_ref_context is False
    with pytest.raises(StateConflictError):
        app.set_ref_context(RefContext(bgr_img=frame))

    # 2. Подкручиваем порог до 50 -> квадрат 80x80 (периметр ~320) находится
    changed = session.set_params(bin_threshold=50, min_ext_contour_len=200)
    assert changed is True
    assert session.is_valid is True
    assert session.context.center is not None

    # 3. Нажимаем Confirm -> фиксируем в AppContext
    confirmed = session.to_ref_context()
    app.set_edit_target(EditTarget.NONE)
    app.set_ref_context(confirmed, path=None)

    assert app.REFC is True
    assert app.is_editing is False
    assert app.can_save_ref_context is True
    assert app.ref_context.bin_threshold == 50


def test_edit_existing_ref_context_and_cancel_preserves_children():
    app = AppContext()
    frame1 = make_synthetic_frame(bg_val=10, obj_val=220)

    # Загружаем готовый RefContext и привязываем MultiROI
    initial_ctx = RefContext(bgr_img=frame1, bin_threshold=100, min_ext_contour_len=150)
    initial_ctx.build()
    app.set_ref_context(initial_ctx, path="refs/part_a.json")
    app.set_multi_roi(MultiROI(ref_context_path="refs/part_a.json"), path="rois/part_a.json")

    assert app.REFC is True
    assert app.ROIS is True

    # Нажимаем Edit -> сессия клонирует существующий RefContext
    app.set_edit_target(EditTarget.REF_CONTEXT)
    session = RefContextSession.from_ref_context(app.ref_context)
    assert session.bin_threshold == 100
    assert session.is_valid is True

    # Обновляем кадр на пустой (Update Frame) -> черновик становится невалидным
    empty_frame = make_synthetic_frame(with_object=False)
    session.update_frame(empty_frame)
    assert session.is_valid is False

    # Нажимаем Cancel -> AppContext, старый RefContext и MultiROI должны остаться нетронутыми
    app.set_edit_target(EditTarget.NONE)

    assert app.REFC is True
    assert app.ROIS is True
    assert app.ref_context_path == "refs/part_a.json"
    assert app.ref_context.ext_contour is not None


def test_confirm_modified_ref_context_cascades_reset():
    app = AppContext()
    frame = make_synthetic_frame()

    ctx = RefContext(bgr_img=frame, bin_threshold=100, min_ext_contour_len=150)
    ctx.build()
    app.set_ref_context(ctx, path="refs/part_a.json")
    app.set_multi_roi(MultiROI(ref_context_path="refs/part_a.json"), path="rois/part_a.json")
    assert app.ROIS is True

    # Редактируем и подтверждаем новый RefContext
    app.set_edit_target(EditTarget.REF_CONTEXT)
    session = RefContextSession.from_ref_context(app.ref_context)
    session.set_params(bin_threshold=110, min_ext_contour_len=150)

    new_ctx = session.to_ref_context()
    app.set_edit_target(EditTarget.NONE)
    app.set_ref_context(new_ctx, path=None)

    # Старый путь и дочерний MultiROI должны сброситься
    assert app.REFC is True
    assert app.ref_context_path is None
    assert app.ROIS is False
