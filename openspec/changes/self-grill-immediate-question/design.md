# Design

## Decisions
1. Правило — в SKILL.md п.2 (наррация), не в question-packs (§2 п.0 —
   verbatim-контракт, не трогаем).
2. Формулировка «zero steps between Да and question 1» запрещает и
   «пересборку пула», и «дополнительный скан»: единственный допустимый
   вызов — сам вызов инструмента с вопросами раунда.
3. Тест — в test_methodology_contract.py (контракт наррации SKILL.md).
