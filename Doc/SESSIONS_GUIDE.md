# Руководство по сессиям редактирования (`RefContextSession` и `MultiROISession`)

Документ описывает архитектуру сессий редактирования (черновиков), их внутренние состояния, жизненный цикл, публичный API и правила взаимодействия с моделями данных и `AppContext`.

---

## 1. Назначение и общие принципы

Сессии редактирования (`sessions/`) реализуют паттерн **изолированного черновика (Draft)**:
* **Независимость от UI и рендеринга:** сессии являются чистыми Python-классами без зависимостей от PySide6 и модулей отрисовки.
* **Защита `AppContext`:** пока пользователь подбирает параметры, двигает слайдеры или перемещает рамки ROI, все изменения происходят исключительно внутри сессии. Подтверждённые сущности в `AppContext` остаются нетронутыми до явного вызова финального `Confirm`.
* **Копирование на входе и выходе:** при инициализации из существующей модели данные клонируются; при фиксации (`to_ref_context()`, `to_multi_roi()`) возвращается новая независимая копия объекта.

---

## 2. `RefContextSession` (Настройка эталонного контекста)

### 2.1. Назначение и состояние
Управляет замороженным BGR-кадром (`_frame`) и перестраивает черновик `RefContext` при изменении параметров бинаризации или обновлении снимка.

**Внутренние атрибуты и свойства:**
* `frame` (`np.ndarray`): текущий замороженный кадр.
* `bin_threshold` (`int`): порог бинаризации.
* `min_ext_contour_len` (`int`): минимальная длина внешнего контура.
* `context` (`RefContext | None`): текущий пересобранный черновик. Всегда содержит актуальную бинарную маску `bin_img` для отрисовки превью, даже если внешний контур не найден.
* `is_valid` (`bool`): `True`, если у `context` успешно вычислены `ext_contour` и `center`. Используется для блокировки/разблокировки кнопки `Confirm`.

### 2.2. Жизненный цикл `RefContextSession`
1. **Инициализация (кнопка `Edit` при `EditTarget.REF_CONTEXT`):**
   * *С чистого листа (`REFC == False`):* вызывается `RefContextSession(frame, ...)` с живым кадром с камеры и дефолтными порогами из `constants.py`.
   * *Правка существующего (`REFC == True`):* вызывается `RefContextSession.from_ref_context(ref_context)`, клонируя исходный снимок и его пороги.
2. **Интерактивная настройка:**
   * Изменение порогов через `set_params(bin_threshold, min_ext_contour_len)` свободно обновляет значения и пересчитывает `context.build()` без принудительного отката слайдеров.
   * Замена снимка на свежий кадр с камеры через `update_frame(new_frame)` (кнопка `Update Frame`) обновляет `_frame` и перестраивает контекст с текущими параметрами.
3. **Завершение:**
   * *Подтверждение (`Confirm`, доступно при `is_valid == True`):* контроллер вызывает `session.to_ref_context()`, сбрасывает `EditTarget.NONE`, передаёт копию в `app_context.set_ref_context(ctx, path=None)` и уничтожает сессию.
   * *Отмена (`Cancel`):* контроллер уничтожает сессию и возвращает `EditTarget.NONE`, не изменяя `AppContext`.

### 2.3. Публичный API `RefContextSession`

| Метод / Свойство | Описание |
| :--- | :--- |
| `RefContextSession(frame, ...)` | Создание новой сессии на основе переданного кадра. |
| `from_ref_context(ref_context)` | Классовый метод создания сессии на основе существующего `RefContext`. |
| `set_params(bin_threshold, min_ext_contour_len)` | Обновление порогов и пересборка черновика (`True`, если значения изменились). |
| `update_frame(new_frame)` | Замена замороженного кадра и пересборка черновика. |
| `rebuild()` | Принудительный пересчёт `RefContext.build()`. |
| `to_ref_context()` | Возврат независимой копии готового `RefContext` (выбрасывает `RuntimeError` при `is_valid == False`). |

---

## 3. `MultiROISession` (Настройка набора зон интереса)

### 3.1. Двухуровневая архитектура и подрежимы (`ROISubMode`)
`MultiROISession` требует валидного `RefContext` с вычисленным `center` и управляет одновременно контейнером `MultiROI` и выбранной зоной `SingleROI`.

Внутри сессии действует машина подсостояний `ROISubMode`:
1. **`ROISubMode.GLOBAL`** (работа на общем кадре `RefContext.bgr_img`):
   * Редактирование списка зон (`add_roi`, `copy_roi`, `delete_roi`, `select_roi`) и геометрии выбранной зоны (`update_geometry`).
   * `has_selection == True`, когда сессия находится в `GLOBAL` и выбрана конкретная зона (`selected_roi is not None`).
2. **`ROISubMode.CONTOUR`** (настройка контура внутри патча выбранной `SingleROI`):
   * Извлекается выровненный патч (`submode_patch_bgr`), настраиваются `cont_bin_threshold` и `min_roi_contour_len`, вычисляются `submode_patch_bin` и `submode_contour`.
3. **`ROISubMode.OCR`** (настройка распознавания текста внутри патча выбранной `SingleROI`):
   * Извлекается патч (`submode_patch_bgr`), настраиваются порог бинаризации `ocr_bin_threshold` и эталонная строка `OCR_expected_str`, вычисляется `submode_patch_bin`.

### 3.2. Правила валидации и инварианты `SingleROI`
* **Взаимоисключающий режим проверки (`ROIValMode`):** каждая `SingleROI` может валидироваться либо по контуру (`ROIValMode.CONTOUR`), либо по тексту (`ROIValMode.OCR`), либо не иметь заданной проверки (`ROIValMode.NONE`).
* **Сброс при изменении геометрии:** любое изменение `offset`, `width`, `height` или `rotation_angle` в `update_geometry()`, а также клонирование через `copy_roi()`, автоматически сбрасывают `val_mode` в `ROIValMode.NONE` и очищают `main_contour`.
* **Отмена через подрежим:** вход в `CONTOUR`/`OCR` и нажатие локальной отмены (`cancel_submode_edit()`) сбрасывают `val_mode` выбранной ROI в `ROIValMode.NONE` и возвращают сессию в `GLOBAL`.
* **Критерий готовности всей сессии (`is_valid`):**
  1. Активен режим `ROISubMode.GLOBAL`.
  2. В контейнере есть хотя бы одна `SingleROI` (`len(rois) >= 1`).
  3. У всех `SingleROI` в контейнере `val_mode != ROIValMode.NONE`.

### 3.3. Жизненный цикл `MultiROISession`
1. **Инициализация (кнопка `Edit` при `EditTarget.MULTI_ROI`, требует `REFC == True`):**
   * Создаётся `MultiROISession(ref_context, multi_roi=app.multi_roi, ref_context_path=app.ref_context_path)`. Если `ROIS == True`, существующие зоны клонируются; иначе создаётся пустой `MultiROI`.
2. **Работа в `GLOBAL`:**
   * Добавление/копирование/удаление зон и изменение их координат мышью (`RoiEditor`) или вводом чисел.
   * Пока активен подрежим `CONTOUR` или `OCR`, все операции уровня `GLOBAL` и финальный `to_multi_roi()` заблокированы (`RuntimeError`).
3. **Настройка проверки для каждой ROI (`CONTOUR` или `OCR`):**
   * Переход через `start_contour_edit()` или `start_ocr_edit()`.
   * Подбор параметров (`update_contour_params` / `update_ocr_params`) до выполнения `can_confirm_submode == True`.
   * Фиксация подрежима через `confirm_contour_edit()` или `confirm_ocr_edit()` (устанавливает соответствующий `ROIValMode` и возвращает в `GLOBAL`), либо сброс через `cancel_submode_edit()`.
4. **Завершение:**
   * *Глобальный `Confirm` (при `is_valid == True`):* контроллер вызывает `session.to_multi_roi()`, переводит `EditTarget.NONE`, фиксирует объект через `app_context.set_multi_roi(m_roi, path=None)` и уничтожает сессию.
   * *Глобальный `Cancel`:* контроллер уничтожает сессию и возвращает `EditTarget.NONE`, сохраняя прежний `MultiROI` в `AppContext`.

### 3.4. Публичный API `MultiROISession`

| Группа | Метод / Свойство | Описание |
| :--- | :--- | :--- |
| **Состояние** | `sub_mode`, `is_global_mode`, `is_contour_mode`, `is_ocr_mode` | Текущий подрежим редактирования. |
| **Состояние** | `selected_name`, `selected_roi`, `has_selection` | Информация об активной выделенной зоне в `GLOBAL`. |
| **Гарды** | `can_confirm_submode`, `is_valid` | Проверки готовности локального подрежима и всей сессии. |
| **Коллекция** | `select_roi(name)`, `add_roi(...)`, `copy_roi(...)`, `delete_roi(name)` | Управление набором `SingleROI` (только в `GLOBAL`). |
| **Геометрия** | `update_geometry(name, offset, width, height, rotation_angle)` | Обновление координат ROI со сбросом `val_mode` в `NONE`. |
| **Контур** | `start_contour_edit()`, `update_contour_params(...)`, `confirm_contour_edit()` | Полный цикл настройки валидации по контуру. |
| **OCR** | `start_ocr_edit()`, `update_ocr_params(...)`, `confirm_ocr_edit()` | Полный цикл настройки валидации по символам. |
| **Подрежим** | `cancel_submode_edit()`, `submode_patch_bgr`, `submode_patch_bin`, `submode_contour` | Отмена подрежима (сброс `val_mode`) и данные для превью патча. |
| **Коммит** | `to_multi_roi()` | Возврат независимой копии готового `MultiROI`. |
