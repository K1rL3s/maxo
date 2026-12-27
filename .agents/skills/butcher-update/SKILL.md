---
name: butcher-update
description: >-
  Используй, когда меняешь контракт MAX Bot API в maxo, правишь
  max-swagger.json или max-swagger.yaml, добавляешь или меняешь типы, enum,
  методы и апдейты либо заново генерируешь src/maxo/types, src/maxo/enums
  и src/maxo/bot/methods
---

# Обновление MAX Bot API через butcher

Сначала прочитай `butcher/AGENTS.md` целиком. Следуй разделу «Обновление
контракта». Генерируй каждый снимок в отдельный пустой каталог через
`--output-dir`. Переноси в `src/maxo` только разницу двух снимков.

Сверь ручные правки и файлы, которые butcher не создаёт, с перечнем
в `references/manual-layer.md`.
