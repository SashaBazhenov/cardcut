![Cardcut](brand/hero.svg)

# Cardcut

Собирайте карточки Ozon и Wildberries из компактного JSON. Редактор работает локально, без GUI и без вызовов языковой модели.

**ChatGPT** собирает вводные, анализирует исходники и конкурентов, пишет ТЗ и проверяет изображения. **Cardcut** вырезает товар, обрабатывает фото, размещает слои, применяет эффекты и экспортирует карточки. JSON хранит проект. Правка не требует перегенерировать всю серию.

В основе подход [Cinecut](https://github.com/isalikov/cinecut): команды и декларативный проект вместо ручной работы в GUI. Cardcut написан на Python. Это не форк Cinecut. Фирменная графика вдохновлена [референсом Cosmos](https://www.cosmos.so/e/995819672); знак и композиция оригинальные.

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
