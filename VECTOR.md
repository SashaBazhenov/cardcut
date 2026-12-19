# Векторные и растровые слои

Редактор работает с JSON, без GUI. `box` задаёт размер слоя долями кадра. Цвет задайте в hex. Непрозрачность: `opacity` от 0 до 1.

| Тип | Поля |
| --- | --- |
| shape | `shape`: rect, ellipse, polygon; `fill`, `stroke`, `stroke_width`, `corners` |
| path | `commands`: M, L, Q, C, Z; `fill`, `stroke`, `stroke_width` |
| icon | `name`: check, grid, pen, layers, paper, eraser, spark, pin, ruler, box, bolt, shield; `stroke` |
| gradient | `gradient`: from, to, direction (vertical, horizontal, diagonal) |
| text | `tracking` в em, `line_spacing`, `align`, размер, цвет, начертание, локальный TTF и источник факта |
| image | contain/cover, `focus`: [x,y], `clip_radius`, тень, вырезка, цветокоррекция |

Порядок `corners`: верхний левый, верхний правый, нижний правый, нижний левый. Радиус и обводка относятся к короткой стороне слоя. Координаты пути относятся к прямоугольнику слоя.

Для растрового слоя `shadow: true` сохраняет прежнюю мягкую тень силуэта. Пресет `apple` использует `shadow: {"type":"contact","opacity":0.24}`: эллиптическая контактная тень строится под видимой нижней границей объекта. Дополнительно можно задать целочисленный `blur` от 1 до 80 px. Непрозрачность контактной тени ограничена 0,5.

```json
{"type":"path","box":[0.12,0.1,0.2,0.2],"commands":[["M",0.18,0.7],["Q",0.5,0.14,0.82,0.7],["L",0.18,0.7],["Z"]],"fill":"#C8EE9D","stroke":"#183329","stroke_width":0.035}
```

`cardmaster svg --layer icon.json --out icon.svg` экспортирует один векторный слой. CLI не импортирует произвольный SVG. Для логотипа используйте утверждённый PNG с прозрачностью и укажите `brand.logo_authorized: true` и `brand.source`.
