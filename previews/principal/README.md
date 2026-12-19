# Cardmaster 0.5.4 — Principal Product Designer

Шесть шаблонов Store, сгенерированных обновлённым локальным движком в пресете `apple`. Демонстрационный товар Forma вымышлен. Исходники не предназначены для публикации как реальный SKU.

![Шесть шаблонов Principal Product Designer](apple-store-gallery.jpg)

| Карточка | Шаблон | Назначение |
| --- | --- | --- |
| [01_cover.jpg](rendered/01_cover.jpg) | `store_showcase` | Целый силуэт, нейтральный фон, контактная тень |
| [02_detail.jpg](rendered/02_detail.jpg) | `store_macro` | Тактильный макрокадр 120–160% |
| [03_detail.jpg](rendered/03_detail.jpg) | `store_lifestyle` | Масштаб товара в интерьере |
| [04_detail.jpg](rendered/04_detail.jpg) | `store_material_story` | Связь фактуры с целым изделием |
| [05_detail.jpg](rendered/05_detail.jpg) | `store_photo_table` | Две характеристики на непрозрачной панели |
| [06_detail.jpg](rendered/06_detail.jpg) | `store_feature_notes` | Три текстовые группы с оригинальными пиктограммами |

## Исходники и проверки

- [Компактный исходный проект](../../examples/design-system/apple-store-pack.json)
- [Развёрнутый JSON-план](apple-store-pack.plan.json)
- [Отчёт рендера](rendered/report.json)
- [Дизайн-ревизия](design-review.json)
- [Исходный обзор движка](rendered/preview.jpg)

```console
python -m cardcut plan examples/design-system/apple-store-pack.json
python -m cardcut render examples/design-system/apple-store-pack.json --out previews/principal/rendered --preview --strict-layout --strict-color
```

Все изображения имеют размер 1200 × 1600. Строгие проверки геометрии и контраста пройдены, предупреждений рендера и находок дизайн-ревизии нет. Правила конкретной категории маркетплейса перед коммерческой публикацией проверяются отдельно.
