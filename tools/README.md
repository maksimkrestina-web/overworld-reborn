# tools/ — генераторы ассетов и данных

Почти всё в `src/main/resources` и часть Java-регистров (`ModItems`, `ModEntities`, `ModBlocks`, `ClientRegistry`,
`ModBlocksClient`) не пишутся руками, а генерируются скриптами из этой папки. Все пути считаются от корня репозитория
(`tools/paths.py`), поэтому скрипты работают из любого клона и из любой текущей папки.

## Что нужно

- Python 3.11+ и `pip install pillow numpy` (для превью ещё `matplotlib`).
- Ванильные файлы Minecraft 1.21.11 (текстуры и `data/minecraft`). Их нельзя класть в репозиторий, поэтому
  `tools/fetch_vanilla.py` скачивает клиентский jar с серверов Mojang, проверяет SHA-1 и распаковывает нужное
  в `tools/.cache/vanilla/1.21.11/` (папка в `.gitignore`). Можно вместо этого указать свою распаковку через
  переменную `OWR_VANILLA`.
- Только для `worldgen.py`: старый сборщик датапака v3 (`part_head.py`, `part_biomes3.py`, `part_caves.py`,
  `part_ores.py`, `part_features3.py`, `part_nbt.py`, `part_sign.py`, `part_structures3.py`). **Его в репозитории нет.**
  Положите файлы в `tools/builder/` или укажите папку через `OWR_BUILDER`. Без них `worldgen.py` остановится
  с понятной ошибкой, а уже сгенерированный `src/main/resources/data` остаётся как есть.

## Порядок запуска

Из корня репозитория:

```sh
python3 tools/fetch_vanilla.py   # один раз
python3 tools/gen_mod.py         # предметы, мобы, блоки, lang, Java-регистры, GeckoLib-модели и анимации
python3 tools/worldgen.py        # весь data/: биомы, фичи, структуры, лут, рецепты (нужен сборщик v3)
./gradlew build                  # или gradle build
```

`gen_mod.py` всегда идёт первым: `worldgen.py` дописывает свои ключи в lang-файлы, которые создаёт `gen_mod.py`.
Свои ключи (таблички, структуры, зелья и т. п.) `worldgen.py` сохраняет в `tools/worldgen_lang.json`, а `gen_mod.py`
подмешивает их сам, так что запуск одного `gen_mod.py` ничего не теряет.

Структуры, нарисованные пользователем, собираются отдельно и кладутся в overrides:

```sh
python3 tools/user_structures/observatory.py tools/overrides/data/overworld_reborn/structure/abandoned_observatory/tower.nbt
python3 tools/user_structures/arena.py       tools/overrides/data/overworld_reborn/structure/boss_arena/crystal.nbt
```

## Что генераторы удаляют и как не потерять ручные правки

| Скрипт | Очищает перед записью (внутри `src/main/resources/assets/overworld_reborn/`, кроме `data/`) |
|---|---|
| `gen_mod.py` | `textures/item`, `textures/entity`, `models/item`, `items`, `reborn_models`, `lang`, `equipment` |
| `worldgen.py` | весь `src/main/resources/data` |

Остальные файлы (Java-регистры, `textures/block`, `blockstates`, `geckolib/…`, `sounds.json`, `icon.png`)
перезаписываются, но не удаляются.

Правила:

1. **Всё, что сделано руками, лежит в `tools/overrides/`** с тем же путём, что и под `src/main/resources/`
   (например `tools/overrides/assets/overworld_reborn/textures/item/star_blade.png`). В конце **каждого**
   генератора эти файлы копируются поверх сгенерированных, поэтому ручная версия всегда побеждает.
2. Если в очищаемых папках есть незакоммиченные изменения, генератор **откажется запускаться** и покажет список
   файлов. Перенесите их в `tools/overrides/` или закоммитьте. `OWR_FORCE=1` разрешает перезаписать их, когда
   так и задумано (закоммиченное всегда можно вернуть через git).
3. Править файлы прямо в `src/main/resources` можно только для быстрой проверки: следующий запуск генератора их заменит.

## Воспроизводимость

Генераторы детерминированы: два запуска подряд дают побайтно одинаковый результат. Случайность везде идёт от
`random.Random(seed)` с зерном из `zlib.crc32(имени)`, а не из `hash()`, который в Python меняется при каждом запуске.
Проверить, что код и закоммиченные файлы совпадают:

```sh
python3 tools/gen_mod.py && git status --short src/
```

Пустой вывод значит, что всё сходится. Другая версия Pillow может сжать PNG иначе: тогда файл помечен как изменённый,
хотя пиксели те же (так было с `icon.png` на Pillow 13). Такие файлы можно просто откатить через `git checkout`.

## Переменные окружения

| Переменная | По умолчанию | Зачем |
|---|---|---|
| `OWR_VANILLA` | `tools/.cache/vanilla/1.21.11` | распакованный клиентский jar Minecraft |
| `OWR_BUILDER` | `tools/builder` | папка с `part_*.py` для `worldgen.py` |
| `OWR_FORCE` | не задана | `1` = перезаписать незакоммиченные изменения в очищаемых папках |

## Остальные скрипты

- Модули, которые вызывает `gen_mod.py`: `content.py` (список предметов и мобов), `sprites*.py`, `icons.py`,
  `armor*.py`, `vrecolor.py`, `blocks.py`, `models.py`, `faces.py`, `geo.py`, `geo_mobs.py`.
- Модули, которые вызывает `worldgen.py`: `dungeons.py`, `tf_features.py`.
- Превью (пишут картинку, в мод ничего не кладут): `geo_render.py`, `geo_preview.py`, `preview_models.py`,
  `preview_sprites.py`, `armor_preview.py`, `dungeon_preview.py`, `sheet.py`, `user_structures/render.py`.
- Описание пользовательских моделей боссов: `user_models/README_*.md`.
