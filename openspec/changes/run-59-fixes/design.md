# Design

## Decisions
1. Правила (Часть A) — wording + contract-тесты: верbatim-пакеты
   неизменяемы по смыслу, номера Rule 1–6 и E-коды не трогаем; новая
   проверка check_map берёт следующий свободный код (G20), новая
   проверка lint_draft — G19 (оба подтверждены свободными grep'ом).
2. Скрипты (Часть B) расширяют существующие проверки без ослабления:
   _config_lookup получает вариант ПВХ-обёртки и ТЧ/колонки (G19);
   check_map — пути форм в backend.target, G7-синоним по выгрузке и
   синоним-префикс/постфикс; G20 — качество what.
3. Форматы spec.json/obj-map.json НЕ меняются (без breaking change):
   синтез-проверки data-driven через _config_lookup + spec.meta.naming;
   naming-словарь получает необязательное поле synonym_postfix
   (обратная совместимость — старые spec.json без него валидны).
4. Синтез-проверки (G7-синоним, G19 ТЧ/колонки, ПВХ-обёртка) читают
   выгрузку через единый _config_lookup — единая точка правды, как G6/G8.
5. Флаги --work (final_gate), --pii (build), --text (check_description) —
   расширяют CLI без изменения существующих вызовов; diff_description.py
   и preflight path guard — новые узкие скрипты.
6. Тесты TEST FIRST: красные тесты на каждый script-элемент (ПВХ-обёртка,
   форм-пути, G7-синоним, G20 what, G19 ТЧ, --work/--pii/--text,
   check_layout whitelist, diff_description, preflight guard), затем
   зелёные + регресс полного suite.