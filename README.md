![Cardmaster](brand/cardmaster.svg)

# Cardmaster

Собирайте карточки Ozon и Wildberries из компактного JSON. Редактор работает локально, без GUI и без вызовов языковой модели.

**ChatGPT** собирает вводные, анализирует исходники и конкурентов, пишет ТЗ и проверяет изображения. **Cardmaster** вырезает товар, обрабатывает фото, размещает слои, применяет эффекты и экспортирует карточки. JSON хранит проект. Правка не требует перегенерировать всю серию.

В основе подход [Cinecut](https://github.com/isalikov/cinecut): команды и декларативный проект вместо ручной работы в GUI. Cardmaster написан на Python. Это не форк Cinecut. Версия 0.3.0 сохраняет команду `cardcut` и старый формат проектов.

## Роль Principal Product Designer

Проект включает [роль Principal Product Designer & Art Director](PRINCIPAL_ROLE.md). Она задаёт премиальную предметную фотографию, сдержанную типографику и проверяемую сетку без копирования активов Apple.

Стиль `apple` использует палитру `#F5F5F7`, `#1D1D1F`, `#6E6E73` и `#BF4800`, трёхуровневую шкалу текста, контактные тени у вырезанных товаров и макрокадрирование 120–160%. Команда `art-brief` возвращает аудит исходников, список ракурсов и промпты с направленным светом, rim-светом и негативным пространством.

```console
cardmaster art-brief ozon --category audio --product "Колонка Forma"
cardmaster render examples/design-system/apple-store-pack.json --out out-apple --preview --strict-layout --strict-color
```

Демонстрационный набор содержит шесть шаблонов Store. Товар вымышленный; исходники не предназначены для публикации как реальный SKU.

## Запуск

Установите Python 3.10 или новее. Откройте папку проекта.

```console
python -m pip install .
cardcut intake
cardcut rules ozon
cardcut validate examples/project.json
cardcut render examples/project.json --out out
```

В `out` появятся обложка, дополнительные карточки и JSON-отчёт. Демотовар вымышленный. Замените его фотографии и данные перед коммерческим использованием.

## Перед первой генерацией

1. Выберите площадку и категорию.
2. Передайте исходники и ТЗ: Figma, локальная папка, TXT, облачная ссылка или вложения в чат.
3. Попросите ChatGPT прочитать [AGENTS.md](AGENTS.md) и проверить [POLICY.md](POLICY.md).
4. Сохраните утверждённые файлы рядом с проектом.
5. Проверьте проект и соберите пробную серию.
6. Исправьте JSON. Соберите один слайд или всю серию.

Figma, облако и вложения обрабатывает ChatGPT с доступными инструментами. CLI читает локальные файлы. Он не скачивает произвольные ссылки, не обращается к кабинетам продавцов и не загружает карточки на площадку.

## Вырезка и точечные правки

```console
cardcut cutout input.jpg cutout.png --method flat --tolerance 35
cardcut cutout input.jpg cutout.png --method mask --mask mask.png
cardcut render examples/project.json --out revision --only 2
```

`flat` работает на однотонном фоне. `mask` принимает готовую маску с размерами оригинала. Для сложного фона можно установить `python -m pip install ".[ai]"` и выбрать `--method ai`. При первом запуске этот вариант загружает веса rembg; обработка изображения идёт локально. Проверьте края после автоматической вырезки.

## Формат проекта v1

См. [рабочий пример](examples/project.json). Координаты `box`: доли ширины и высоты, `[x, y, w, h]`. Порядок слоёв идёт от фона к переднему плану. Относительные пути ведут внутрь папки проекта.

| Слой | Поля |
| --- | --- |
| `image` | `src`, `box`, `fit` (contain или cover), `trim`, `shadow`, `adjust`, `cutout` |
| `text` | `value`, `evidence`, `box`, `size` (доля высоты), `color`, `bold`, `align`, `font` (путь к TTF) |
| `rect`, `ellipse`, `line` | `box`, `fill`; для прямоугольника можно задать `radius` (доля ширины) |

`adjust`: brightness, contrast, saturation, sharpness, blur. `cutout`: method, tolerance для flat, file для mask. Форматы экспорта: jpeg, png, webp. В `report.json` перечислены размеры, вес и предупреждения. Ручная проверка обязательна.

Для работы без установки используйте `python -m cardcut` после установки Pillow. Код завершения: 0 при успехе, 2 при ошибке. Вывод команд предназначен для чтения агентом.

## Проверка

```console
python -m unittest discover -s tests -v
```

Cardcut применяет принципы ясности ASD-STE100. Это не сертификация соответствия.

![Three cards from the fictional LITR demo](brand/demo.jpg)

## Библиотека шаблонов

ChatGPT указывает `template`, `reason` и `slots` в задании. Редактор разворачивает рецепт в слои.
Доступны пять типов: обложка, выгода, характеристики, сценарий и комплект.

```console
cardcut templates
cardcut templates specs
cardcut validate examples/template-project.json
cardcut render examples/template-project.json --out out-templates
```

Команда `cardcut plan examples/template-project.json` печатает полный проект слоёв.
Сохраните его в папке исходного проекта, чтобы сохранить относительные пути.
Для ручного редактирования меняйте слои в развёрнутом проекте.
См. [библиотеку сеток](TEMPLATES.md) и [исследование карточек](RESEARCH.md).

![Five templates rendered at thumbnail size](brand/templates-demo.jpg)

## Cardmaster 0.3.0

Движок без интерфейса. Языковая модель готовит арт-дирекцию, факты и список исходников. Доступный генератор создаёт фон и сцены; CLI работает с готовыми файлами.

```console
python -m pip install .
cardmaster styles
cardmaster art-brief ozon --category stationery --product "Чёрный карандаш"
cardmaster render examples/editorial/project.json --out out-editorial --preview
cardmaster svg --icon eraser --out eraser.svg
```

Выберите `style`: `apple`, `editorial`, `studio` или `workshop`. Старые проекты без `style` используют классические сетки. Пресет `apple` включает роль Principal Product Designer. У пресетов разные композиции обложек: предметная плоскость, студийный модуль и сценический кадр. Тип слайда определяет композицию остальных карточек.

У ручных слоёв есть формы, контуры Bézier, SVG-экспорт, иконки, градиент, обводка, независимые скругления, прозрачность и настройка межбуквенного и межстрочного интервала. Растровые слои поддерживают обрезку с точкой фокуса, вырезку, коррекцию, тени и скругления. Это автоматизация типовых операций, не полноценная замена Photoshop и Illustrator.

[Арт-дирекция и источники](ART_DIRECTION.md) · [Спецификация слоёв](VECTOR.md)

![Демосерия Cardmaster](brand/editorial-preview.jpg)

![Три варианта обложки](brand/cover-styles.jpg)

## Обложка с УТП и официальной маркировкой

Режим `retail` добавляет 2–3 коротких подтверждённых тезиса и отдельные места для бренда и знаков. Он сохраняет чистую обложку как альтернативу. См. [схему обложки и правила маркировки](RETAIL_COVER.md).

```console
cardmaster render examples/retail/project.json --out out-retail --preview
```

## Коллекция Store

Пять композиций с разной ролью кадра: белая витрина, двухтонная сцена, макро, сплит фактур и паттерн. Смотрите [наблюдения, типографику и правила](STORE_LAYOUTS.md).

```console
cardmaster review examples/store/retail-pack.json
cardmaster render examples/store/retail-pack.json --out out-store --preview
```

![Четыре сценария демонстрационной серии Store](brand/store-preview.jpg)

### Система сеток и примеры 0.5

[Смотрите 22 редактируемых примера](examples/design-system/README.md) и [правила Store](STORE_LAYOUTS.md#система-компоновки-05). Используйте варианты товара, галереи, плашки, пиктограммы, текстовые карточки и таблицы на одной сетке.

Read the [mandatory layout contract](LAYOUT_CONTRACT.md) before you change the UI or a template. Store exports check text geometry by default. Add `--strict-layout` when you validate, review, or render a project that uses manual layers or legacy templates.

Use the [color contract](COLOR_CONTRACT.md) for the frontend palette and card exports. Store renders enforce text contrast on the composed backdrop. For other recipes, add `--strict-color` to `render`. The exporter embeds an sRGB ICC profile.

See [the WWDC design map](WWDC_DESIGN_MAP.md) for evidence-first materials, concentric panels, original glyphs, and grouped headings.

### Превью библиотеки Store

[21 шаблон, три листа и отдельные JPG 1200×1600](previews/store/README.md).
