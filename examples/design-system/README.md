# Cardmaster 0.5: 22 примера Store

Каждый JSON показывает один рецепт. Если в JSON две карточки, первая служит обязательной обложкой, а вторая показывает выбранный шаблон. Все товары вымышлены. Не публикуйте тестовые карточки как карточки реальных SKU.

## Сначала откройте

- `apple-store-pack.json` — шесть шаблонов в новой роли Principal Product Designer: витрина, макро, интерьер, материал, фототаблица и текстовые группы.
- `store_feature_gallery.json` — карандаш: общий вид и две детали.
- `store_customization.json` — LITR: три цвета и центрированные подписи.
- `store_showcase.json` — Forma: две плашки и логотип.
- `store_icon_list.json` — Forma: список с оригинальными одноцветными пиктограммами.
- `store_compare.json` — таблица сравнения трёх цветов LITR.
- `store_photo_table.json` — заголовок и таблица поверх фото сцены.

## Рендер и проверка

В корне проекта выполните:

```console
python -m cardcut render examples/design-system/apple-store-pack.json --out demo-out/apple --preview --strict-layout --strict-color
python -m cardcut render examples/design-system/store_customization.json --out demo-out/litr --only 2 --preview
python -m cardcut render examples/design-system/store_showcase.json --out demo-out/forma --preview
python -m cardcut templates store_compare
```

В отдельном примере из двух карточек отчёт Ozon может рекомендовать больше изображений. Это рекомендация о длине набора, а не ошибка слоёв. Перед публикацией проверьте правила продавца для категории.

Новые примеры: `store_material_story.json` (макро и целый товар) и `store_feature_notes.json` (пиктограммы, заголовки и текст). Для обоих укажите `--only 2 --strict-layout --strict-color`, чтобы получить карточку без технической обложки.
