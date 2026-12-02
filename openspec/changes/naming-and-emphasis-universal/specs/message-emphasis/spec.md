# Spec Delta

## ADDED Requirements

### Requirement: Элемент user-message-emphasis
Каталог MUST содержать элемент user-message-emphasis: детекция по
структуре Word (run с italic и/или w:color ≠ auto/чёрный внутри абзаца
тела), атрибуты {italic, bold, color}. Присутствие считается по
образцам; в образцах без конвенции элемент отсутствует (двухуровневое
присутствие), спецификация не создаётся.

#### Scenario: образец с выделенными сообщениями
- **WHEN** в образце фрагменты с italic + нечёрным цветом
- **THEN** элемент извлечён (specimen), конвенция в spec.meta.message_emphasis

#### Scenario: образец без выделений
- **WHEN** все run абзацев тела стандартного начертания
- **THEN** элемента нет, spec.meta.message_emphasis = null

### Requirement: Рендер и линт конвенции
Рендер MUST применять spec.meta.message_emphasis к сообщениям,
помеченным в draft служебным маркером; линт MUST падать, если
сообщение помечено при message_emphasis = null.

#### Scenario: помеченное сообщение при наличии конвенции
- **WHEN** draft содержит маркер сообщения, message_emphasis задана
- **THEN** в DOCX фрагмент с italic/color по конвенции

#### Scenario: маркер без конвенции
- **WHEN** message_emphasis = null, маркер в draft
- **THEN** FAIL «в образцах нет шаблона сообщений — убери маркер»
