# -*- coding: utf-8 -*-
"""Тест check_deps (preflight): обход готового файла references/deps.yaml.

Позитив: enabled-строки вызывают dispatch, disabled → [SKIP]; записи вне
шаблона → [FAIL] (version-consistency); готовый файл отсутствует → [FAIL].
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402
from yaml import safe_dump  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


TMP = tempfile.mkdtemp(prefix="deps-test-")
SKILL_DIR = os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz")
READY = os.path.join(SKILL_DIR, "references", "deps.yaml")
TEMPLATE = os.path.join(SKILL_DIR, "references", "deps.template.ru.yaml")


def mk_ready(root, rows):
    """rows: [(section, name, enabled)] → готовый файл.

    required/platforms копируются из шаблона (PF-02): синтетический файл должен
    проходить ту же валидацию, что и настоящий.
    """
    from yaml import safe_load
    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = safe_load(f)
    tpl_meta = {}
    for section, items in tpl.items():
        for it in items or []:
            if isinstance(it, dict):
                tpl_meta[(section, str(it.get("name") or "").strip())] = it
            elif isinstance(it, str):
                tpl_meta[(section, it.strip())] = {"name": it.strip(), "required": True}
    p = os.path.join(root, "deps.yaml")
    data = {}
    for section, name, enabled in rows:
        entry = {"name": name, "enabled": enabled}
        meta = tpl_meta.get((section, name))
        if meta is not None:
            if meta.get("required", True) is False:
                entry["required"] = False
            if meta.get("platforms"):
                entry["platforms"] = list(meta["platforms"])
            entry["phase"] = meta.get("phase", "A")
        else:
            entry["phase"] = "A"
        data.setdefault(section, []).append(entry)
    with open(p, "w", encoding="utf-8") as f:
        f.write(safe_dump(data, allow_unicode=True, sort_keys=False, width=120))
    return p


# --- шапка шаблона: ровно два слова
with open(TEMPLATE, encoding="utf-8") as f:
    lines = f.read().splitlines()
run("header-two-words", lines[0].strip() == "# Dependency Manifest")


def fake_dispatch(name, work, ctx):
    return ["[%s] dispatch-called: %s" % (name, name)]


# --- enabled-строка → вызван dispatch; порядок файлов сохранён
ready = mk_ready(TMP, [("skills", "grilling", True),
                        ("rendering", "libreoffice", True)])
out = " ".join(preflight.check_deps(TMP, ready_path=ready, dispatch=fake_dispatch))
run("enabled-rows-dispatch", "grilling" in out and "libreoffice" in out)


def spy_dispatch(name, work, ctx):
    spy["names"].append(name)
    return ["[OK]"]


spy = {"names": []}
ready = mk_ready(TMP, [("unica", "unica MCP plugin", True),
                       ("skills", "grilling", True),
                       ("rendering", "libreoffice", True)])
# шаблонный состав нужен — верим настоящему шаблону
preflight._load_dep_template(TEMPLATE)
preflight.check_deps(TMP, ready_path=ready, template_path=TEMPLATE, dispatch=spy_dispatch)
run("file-order-preserved", spy["names"] == ["unica MCP plugin", "grilling", "libreoffice"])

# --- disabled-строка → [SKIP], dispatch НЕ вызывается для неё
spy2 = {"names": []}
def spy2_dispatch(name, work, ctx):
    spy2["names"].append(name)
    return ["[OK]"]

ready = mk_ready(TMP, [("skills", "grilling", True),
                       ("rendering", "libreoffice", False)])
out = " ".join(preflight.check_deps(TMP, ready_path=ready, template_path=TEMPLATE, dispatch=spy2_dispatch))
run("disabled-row-skip", "[SKIP]" in out and "libreoffice" in out)
run("disabled-row-not-dispatched", "libreoffice" not in spy2["names"] and "grilling" in spy2["names"])

# --- запись вне шаблона → [FAIL]
ready = mk_ready(TMP, [("tools", "totally-unknown-dep", True)])
out = " ".join(preflight.check_deps(TMP, ready_path=ready, template_path=TEMPLATE, dispatch=fake_dispatch))
run("unknown-row-fail", "[FAIL]" in out and "totally-unknown-dep" in out)

# --- готовый файл отсутствует → [FAIL]
out = " ".join(preflight.check_deps(TMP, ready_path=os.path.join(TMP, "no_such_ready.yaml")))
run("missing-ready-fail", "[FAIL]" in out)

# --- готовый файл генерируемый: состав == шаблону, всё enabled
import gen_deps  # noqa: W0612  (scripts dir already on sys.path)

try:
    entries = gen_deps.load_template()
    names_from_template = [name for _, name in entries]
    with open(READY, encoding="utf-8") as f:
        ready_txt = f.read()
    from yaml import safe_load
    data = safe_load(ready_txt)
    names_from_ready = []
    all_enabled = True
    for section, items in data.items():
        for it in items:
            names_from_ready.append(it["name"])
            if not it.get("enabled", True):
                all_enabled = False
    run("generated-ready-matches-template", names_from_ready == names_from_template)
    run("generated-ready-all-enabled", all_enabled)
except ImportError:
    # gen_deps.py может отсутствовать — тест не должен падать молча
    run("generated-ready-matches-template", False)
    run("generated-ready-all-enabled", False)

# --- некорректное enabled не должно молча превращаться в disabled
for invalid in ("tru", "enabled", "", "2"):
    ready = mk_ready(TMP, [("rendering", "libreoffice", True)])
    with open(ready, encoding="utf-8") as f:
        raw = f.read()
    # safe_dump may quote strings; replace the generated boolean explicitly.
    raw = raw.replace("enabled: true", "enabled: " + repr(invalid))
    with open(ready, "w", encoding="utf-8") as f:
        f.write(raw)
    out = " ".join(preflight.check_deps(
        TMP, ready_path=ready, template_path=TEMPLATE, dispatch=fake_dispatch))
    run("invalid-enabled-%r-fails" % invalid,
        "[FAIL]" in out and "некорректное значение enabled" in out)

# --- допустимые строковые значения false/true сохраняют ожидаемую семантику
for value, expected_skip in (("false", True), ("true", False), ("off", True), ("on", False)):
    ready = mk_ready(TMP, [("rendering", "libreoffice", True)])
    with open(ready, encoding="utf-8") as f:
        raw = f.read()
    raw = raw.replace("enabled: true", "enabled: " + value)
    with open(ready, "w", encoding="utf-8") as f:
        f.write(raw)
    out = " ".join(preflight.check_deps(
        TMP, ready_path=ready, template_path=TEMPLATE, dispatch=fake_dispatch))
    run("enabled-%s-semantics" % value,
        ("[SKIP]" in out) == expected_skip)


# --- W02: фазовый вызов — строка будущей фазы → DEFERRED, не dispatch
def phase_spy(name, work, ctx):
    spy_phase["names"].append(name)
    return ["[OK]"]

spy_phase = {"names": []}
ready = mk_ready(TMP, [("unica", "unica MCP plugin", True),
                       ("unica", "v8project.yaml (work folder)", True)])
out = " ".join(preflight.check_deps(TMP, ready_path=ready, template_path=TEMPLATE,
                                     dispatch=phase_spy, phase="A"))
run("phase-a-defers-future-row", "DEFERRED" in out and "v8project" in out)
run("phase-a-does-not-dispatch-future-row",
    "v8project.yaml (work folder)" not in spy_phase["names"])
run("phase-a-dispatches-current-row", "unica MCP plugin" in spy_phase["names"])

spy_phase = {"names": []}
out = " ".join(preflight.check_deps(TMP, ready_path=ready, template_path=TEMPLATE,
                                     dispatch=phase_spy, phase="B"))
run("phase-b-dispatches-current-row", "v8project.yaml (work folder)" in spy_phase["names"])
run("phase-b-does-not-dispatch-past-row", "unica MCP plugin" not in spy_phase["names"])
run("phase-b-does-not-defer-past-row", "DEFERRED" not in out)

# --- W02: future/past optional rows respect phase before SKIP; phase drift fails.
phase_tpl = os.path.join(TMP, "phase-template.yaml")
phase_ready = os.path.join(TMP, "phase-ready.yaml")
phase_template_data = {
    "phase_a": [{"id": "optional.a", "name": "optional-a", "phase": "A", "required": False}],
    "phase_b": [{"id": "optional.b", "name": "optional-b", "phase": "B", "required": False}],
}
phase_ready_data = {
    "phase_a": [{"id": "optional.a", "name": "optional-a", "phase": "A", "required": False, "enabled": False}],
    "phase_b": [{"id": "optional.b", "name": "optional-b", "phase": "B", "required": False, "enabled": False}],
}
for path, data in ((phase_tpl, phase_template_data), (phase_ready, phase_ready_data)):
    with open(path, "w", encoding="utf-8") as f:
        f.write(safe_dump(data, allow_unicode=True, sort_keys=False))
out_a = " ".join(preflight.check_deps(TMP, ready_path=phase_ready, template_path=phase_tpl,
                                     dispatch=fake_dispatch, phase="A"))
run("future-disabled-row-is-deferred",
    "[DEFERRED]" in out_a and "optional-b" in out_a
    and "[SKIP] deps: [phase_b] optional-b" not in out_a)
out_b = " ".join(preflight.check_deps(TMP, ready_path=phase_ready, template_path=phase_tpl,
                                     dispatch=fake_dispatch, phase="B"))
run("past-disabled-row-is-not-skipped",
    "[SKIP] deps: [phase_a] optional-a" not in out_b and "[DEFERRED]" not in out_b)
run("current-disabled-row-remains-skipped",
    "[SKIP] deps: [phase_b] optional-b" in out_b)
phase_drift_data = {
    "phase_a": [{"id": "optional.a", "name": "optional-a", "phase": "B", "required": False, "enabled": True}],
    "phase_b": [{"id": "optional.b", "name": "optional-b", "phase": "B", "required": False, "enabled": True}],
}
phase_drift = os.path.join(TMP, "phase-drift.yaml")
with open(phase_drift, "w", encoding="utf-8") as f:
    f.write(safe_dump(phase_drift_data, allow_unicode=True, sort_keys=False))
out_drift = " ".join(preflight.check_deps(TMP, ready_path=phase_drift, template_path=phase_tpl,
                                         dispatch=fake_dispatch, phase="all"))
run("ready-template-phase-drift-fails",
    "[FAIL]" in out_drift
    and "required/platforms/phase" in out_drift
    and "phase=A" in out_drift
    and "phase=B" in out_drift)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
