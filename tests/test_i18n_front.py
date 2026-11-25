"""
Frontend tillari (static/js/i18n.js + app.js) Node testlarini ishga tushiradi.
Node o'rnatilmagan bo'lsa test o'tkazib yuboriladi (skip).
Mutatsiya testlari: i18n.js nusxasi buzilsa Node to'plami yiqilishi kerak.
"""

import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUITE = os.path.join(ROOT, "tests", "js", "run_i18n_tests.js")
I18N_JS = os.path.join(ROOT, "static", "js", "i18n.js")


def _run(node, i18n_path=None):
    env = dict(os.environ)
    if i18n_path:
        env["I18N_JS"] = str(i18n_path)
    return subprocess.run([node, SUITE], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)


@pytest.fixture(scope="module")
def node():
    exe = shutil.which("node")
    if exe is None:
        pytest.skip("node o'rnatilmagan - i18n frontend testlari o'tkazib yuborildi")
    return exe


def _en_block(src):
    """en lug'ati boshlanishi (indeks): mutatsiya faqat shundan keyingi qismga tegadi."""
    i = src.index("    en: {")
    return i


def test_i18n_suite_passes(node):
    proc = _run(node)
    assert proc.returncode == 0, "Node i18n testlari yiqildi:\n" + proc.stdout + proc.stderr
    assert "FAIL" not in proc.stdout


def test_mutation_missing_en_key_fails_key_set_check(node, tmp_path):
    with open(I18N_JS, encoding="utf-8") as f:
        src = f.read()
    start = _en_block(src)
    line = '      btn_analyze: "Analyze",\n'
    assert src.count(line, start) == 1
    mutated = src[:start] + src[start:].replace(line, "", 1)
    p = tmp_path / "i18n_mut.js"
    p.write_text(mutated, encoding="utf-8")
    proc = _run(node, p)
    assert proc.returncode != 0
    assert "FAIL  (a) uz va en kalit to'plamlari teng" in proc.stdout


def test_mutation_uzbek_apostrophe_in_en_fails_residue_check(node, tmp_path):
    with open(I18N_JS, encoding="utf-8") as f:
        src = f.read()
    start = _en_block(src)
    old = 'btn_analyze: "Analyze"'
    assert src.count(old, start) == 1
    mutated = src[:start] + src[start:].replace(old, 'btn_analyze: "Tahlil qil o\'zim"', 1)
    p = tmp_path / "i18n_mut2.js"
    p.write_text(mutated, encoding="utf-8")
    proc = _run(node, p)
    assert proc.returncode != 0
    assert "FAIL  (e) en qiymatlarida" in proc.stdout
