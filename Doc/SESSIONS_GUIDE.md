# Руководство по сессиям редактирования (`RefContextSession`, `MultiROISession`, `ValProtocolSession`)

Документ описывает архитектуру сессий редактирования (черновиков), их внутренние состояния, жизненный цикл, публичный API и правила взаимодействия с моделями данных и `AppContext`.

---

## 1. Назначение и общие принципы

Сессии редактирования (`sessions/`) реализуют паттерн **изолированного черновика (Draft)**:
* **Независимость от UI и рендеринга:** сессии являются чистыми Python-классами без зависимостей от PySide6 и модулей отрисовки.
* **Защита `AppContext`:** пока пользователь подбирает параметры, двигает слайдеры или перемещает рамки ROI, все изменения происходят исключительно внутри сессии. Подтверждённые сущности в `AppContext` остаются нетронутыми до явного вызова финального `Confirm`.
* **Копирование на входе и выходе:** при инициализации из существующей модели данные клонируются; при фиксации (`to_*()`) возвращается новая независимая копия объекта.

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

## 3. `MultiROISession` (Геометрическое размещение зон интереса)

### 3.1. Назначение и состояние
`MultiROISession` требует валидного `RefContext` с вычисленным `center` и отвечает **исключительно за геометрическую разметку и состав зон** (`SingleROI`). Валидационные правила и пороги в этой сессии отсутствуют — они настраиваются позже в `ValProtocolSession`.

**Внутренние атрибуты и свойства:**
* `ref_context` (`RefContext`): эталонный контекст (только для чтения).
* `multi_roi` (`MultiROI`): редактируемый черновик контейнера зон.
* `selected_name` (`str | None`), `selected_roi` (`SingleROI | None`): текущая выбранная зона.
* `has_selection` (`bool`): `True`, если выбрана конкретная зона (разрешает операции `copy_roi`, `delete_roi`, `update_geometry`).
* `is_valid` (`bool`): `True`, если в черновике размещена **хотя бы одна** `SingleROI` (`len(rois) > 0`).

### 3.2. Жизненный цикл `MultiROISession`
1. **Инициализация (кнопка `Edit` при `EditTarget.MULTI_ROI`, требует `REFC == True`):**
   * Создаётся `MultiROISession(ref_context, multi_roi=app.multi_roi, ref_context_path=app.ref_context_path)`. Если `ROIS == True`, существующие зоны клонируются; иначе создаётся пустой `MultiROI`.
2. **Интерактивное размещение:**
   * Добавление (`add_roi`), клонирование со смещением (`copy_roi`), удаление (`delete_roi`) и выбор (`select_roi`) зон.
   * Изменение координат (`offset`, `width`, `height`, `rotation_angle`) через `update_geometry()` при перетаскивании в `RoiEditor` или при вводе чисел в форму.
3. **Завершение:**
   * *Подтверждение (`Confirm`, доступно при `is_valid == True`):* контроллер вызывает `session.to_multi_roi()`, переводит `EditTarget.NONE`, фиксирует объект через `app_context.set_multi_roi(m_roi, path=None)` и уничтожает сессию.
   * *Отмена (`Cancel`):* контроллер уничтожает сессию и возвращает `EditTarget.NONE`, сохраняя прежний `MultiROI` в `AppContext`.

### 3.3. Публичный API `MultiROISession`

| Группа | Метод / Свойство | Описание |
| :--- | :--- | :--- |
| **Состояние** | `ref_context`, `multi_roi`, `selected_name`, `selected_roi` | Доступ к эталону, черновику контейнера и активной зоне. |
| **Гарды** | `has_selection`, `is_valid` | Проверки наличия выделенной зоны и готовности набора (>= 1 ROI). |
| **Коллекция** | `select_roi(name)`, `add_roi(...)`, `copy_roi(...)`, `delete_roi(name)` | Управление набором геометрических зон `SingleROI`. |
| **Геометрия** | `update_geometry(name, offset, width, height, rotation_angle)` | Обновление координат, размеров и угла поворота зоны. |
| **Коммит** | `to_multi_roi()` | Возврат независимой копии готового `MultiROI`. |

---

## 4. `ValProtocolSession` (Настройка рецепта валидации)

### 4.1. Назначение и архитектура
`ValProtocolSession` отвечает за создание и редактирование `ValProtocol` (`EditTarget.VAL_PROTOCOL`). Сессия требует валидного `RefContext` с вычисленным центром и опционально принимает `MultiROI` (если `ROIS == True`).

Внутри сессии действует машина подсостояний `ProtocolSubMode`:
1. **`ProtocolSubMode.GLOBAL`** (общий вид протокола):
   * Управление конвейером предобработки всего изображения (`preprocess_steps`) с живым пересчётом превью `global_preprocessed_img`.
   * Настройка глобального порога совпадения внешнего контура (`ext_contour_match_threshold`).
   * Выбор конкретной зоны из `MultiROI` (`select_roi`) для перехода к настройке её правила (`ROIValRule`), если `has_rois == True`.
2. **`ProtocolSubMode.CONTOUR`** (настройка проверки по контуру для выбранной ROI):
   * Вырезает выровненный патч из **глобально предобработанного** эталонного кадра (`_preprocessed_full_img`).
   * Позволяет настроить индивидуальный конвейер локальной предобработки патча (`submode_steps`), порог бинаризации (`cont_bin_threshold`), минимальную длину контура (`min_roi_contour_len`) и индивидуальный порог совпадения контура (`contour_match_threshold`).
   * Формирует превью предобработанного патча (`submode_preprocessed_patch`), бинарного патча (`submode_bin_patch`) и найденного контура (`submode_contour`).
3. **`ProtocolSubMode.OCR`** (настройка распознавания символов для выбранной ROI):
   * Вырезает патч из глобально предобработанного эталонного кадра, позволяет настроить локальную предобработку (`submode_steps`), порог бинаризации (`ocr_bin_threshold`) и ожидаемую эталонную строку (`OCR_expected_str`).

### 4.2. Инварианты и правила сброса
* **Синхронизация с `MultiROI`:** при старте сессии словарь `roi_rules` строго приводится в соответствие с ключами `multi_roi.rois` (для новых зон создаётся пустое правило `ROIValRule(val_mode=ROIValMode.NONE)`).
* **Сброс при изменении глобальной предобработки:** любое добавление, удаление, перемещение или изменение параметров шага в глобальном конвейере `preprocess_steps` автоматически сбрасывает `val_mode` в `ROIValMode.NONE` для всех ROI, так как изменяется исходное изображение для вырезания патчей.
* **Локальные `Confirm` и `Cancel` в подрежимах:**
  * `confirm_contour_edit()` / `confirm_ocr_edit()` фиксируют локальный конвейер предобработки, пороги и эталонные данные в `roi_rules[selected_roi_name]`, выставляя соответствующий `ROIValMode`, и возвращают сессию в `GLOBAL`.
  * `cancel_submode_edit()` сбрасывает правило выбранной ROI в `ROIValRule(val_mode=ROIValMode.NONE)` и возвращает сессию в `GLOBAL`.
* **Критерий готовности всей сессии (`is_valid`):**
  1. Активен режим `ProtocolSubMode.GLOBAL`.
  2. Задан глобальный порог внешнего контура (`ext_contour_match_threshold is not None`).
  3. Если `MultiROI` присутствует (`has_rois == True`), для **каждой** зоны в `multi_roi.rois` задано правило с `val_mode != ROIValMode.NONE`.

### 4.3. Жизненный цикл `ValProtocolSession`
1. **Инициализация (кнопка `Edit` при `EditTarget.VAL_PROTOCOL`, требует `REFC == True`):**
   * Создаётся `ValProtocolSession(ref_context, multi_roi=app.multi_roi, val_protocol=app.val_protocol, ...)`, клонируя существующий протокол или инициализируя новый с дефолтными порогами.
2. **Работа в `GLOBAL` и подрежимах:**
   * Пока активен подрежим `CONTOUR` или `OCR`, все операции уровня `GLOBAL` и финальный `to_val_protocol()` заблокированы (`RuntimeError`).
3. **Завершение:**
   * *Глобальный `Confirm` (при `is_valid == True`):* контроллер вызывает `session.to_val_protocol()`, переводит `EditTarget.NONE`, фиксирует объект через `app_context.set_val_protocol(prot, path=None)` и уничтожает сессию.
   * *Глобальный `Cancel`:* контроллер уничтожает сессию и возвращает `EditTarget.NONE`, сохраняя прежний `ValProtocol` в `AppContext`.

### 4.4. Публичный API `ValProtocolSession`

| Группа | Метод / Свойство | Описание |
| :--- | :--- | :--- |
| **Состояние** | `sub_mode`, `is_global_mode`, `is_contour_mode`, `is_ocr_mode` | Текущий подрежим редактирования протокола. |
| **Состояние** | `has_rois`, `selected_roi_name`, `selected_rule`, `has_roi_selection` | Доступ к выбранной ROI и её правилу в режиме `GLOBAL`. |
| **Гарды** | `can_confirm_submode`, `is_valid` | Проверки готовности локального подрежима и всего протокола. |
| **Превью** | `global_preprocessed_img`, `submode_preprocessed_patch`, `submode_bin_patch`, `submode_contour` | Изображения и контуры для рендеринга превью в UI. |
| **Глобальные** | `set_ext_contour_match_threshold(val)`, `select_roi(name)` | Настройка общего порога внешнего контура и выбор ROI. |
| **Фильтры (Global)** | `add_global_step(...)`, `remove_global_step(idx)`, `move_global_step(from, to)`, `update_global_step(...)` | Управление глобальным конвейером предобработки (со сбросом `roi_rules`). |
| **Фильтры (ROI)** | `add_submode_step(...)`, `remove_submode_step(idx)`, `move_submode_step(from, to)`, `update_submode_step(...)` | Управление локальным конвейером предобработки патча в `CONTOUR`/`OCR`. |
| **Контур ROI** | `start_contour_edit()`, `update_contour_params(...)`, `confirm_contour_edit()` | Полный цикл настройки контура и индивидуального порога совпадения. |
| **OCR ROI** | `start_ocr_edit()`, `update_ocr_params(...)`, `confirm_ocr_edit()` | Полный цикл настройки бинаризации и ожидаемой строки OCR. |
| **Отмена подрежима** | `cancel_submode_edit()` | Сброс правила выбранной ROI в `NONE` и возврат в `GLOBAL`. |
| **Коммит** | `to_val_protocol()` | Возврат независимой копии готового `ValProtocol`. |
