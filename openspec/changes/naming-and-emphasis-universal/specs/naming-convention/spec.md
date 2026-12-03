# Spec Delta

## ADDED Requirements

### Requirement: Вывод конвенции имён из данных
extract MUST выводить `spec.meta.naming = {prefix, role_pattern}`:
префикс — мажоритарный строчный префикс существующих объектов
расширения (ObjectBelonging owned) в cfe; при отсутствии cfe — из имён
образцов. Неоднозначно (нет мажориты) или пусто → null.

#### Scenario: у расширения есть префикс
- **WHEN** в cfe объекты рткХ, рткУ
- **THEN** spec.meta.naming.prefix = «ртк», вопрос про имена новых
  объектов не задаётся (ответ определён)

#### Scenario: конвенции нет
- **WHEN** выгрузка без префиксов и образцы без повторяющегося префикса
- **THEN** naming = null; имена новых объектов — USER-ONLY вопрос
  (question-necessity-gate)

### Requirement: G7 использует выведенный префикс
check_map MUST проверять имена по spec.meta.naming.prefix без
--prefix; явный --prefix перекрывает.

#### Scenario: старый вызов без --prefix
- **WHEN** check_map вызван без --prefix, в spec.meta.naming.prefix «ртк»
- **THEN** новый объект без «ртк» → G7 FAIL (как с --prefix)

#### Scenario: нет naming и нет --prefix
- **WHEN** naming = null, --prefix не передан
- **THEN** префиксная часть G7 пропускается (не FAIL)
