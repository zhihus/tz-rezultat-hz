# Tasks

## Часть B — naming
- [x] 1.1 Красные тесты tests/test_naming_convention.py: cfe с рткХ/рткУ →
  prefix «ртк»; объекты без общего префикса → null; naming=null +
  --prefix отсутствует → G7 без префиксных FAIL; naming=«ртк» без
  --prefix → G7 FAIL на новом объекте без префикса.
- [x] 1.2 extract_spec: _derive_naming (cfe → образцы) в spec.meta.naming.
- [x] 1.3 check_map: эффективный префикс (args.prefix || spec.meta.naming.prefix);
  каталог new-roles-section без «ртк…/кк…».
- [x] 1.4 Зелёный + регресс test_run59_p3_checkmap, test_check_map_g9_new.

## Часть A — message emphasis
- [x] 2.1 Красные тесты tests/test_message_emphasis.py: синтетический DOCX
  с italic+цветом → элемент и конвенция; DOCX без выделений → null;
  render применяет конвенцию к маркеру; линт FAIL маркер-без-конвенции.
- [x] 2.2 Каталог + extract specimen-ветка + spec.meta.message_emphasis.
- [x] 2.3 build_from_spec: маркер [СООБЩЕНИЕ: …] → run по конвенции;
  lint_draft: маркер при null → FAIL.
- [x] 2.4 Зелёный + регресс suite.

## Закрытие
- [x] 3.1 Зеркала (scripts + yaml → конвейер/ и ~/.agents), sync_check
  «чисто», полный suite, openspec validate, коммит.
