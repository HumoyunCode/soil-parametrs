"""
Frontend (static/js/app.js) xulq testlarini Node orqali ishga tushiradi.
Node o'rnatilmagan bo'lsa test o'tkazib yuboriladi (skip).
"""

import json
import os
import re
import shutil
import subprocess

import pytest

import ekin_tavsiya

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE_SUITE = os.path.join(ROOT, "tests", "js", "run_app_tests.js")


def _texture_rows():
    """Python usda_sinf natijalari: [clay, sand, silt, sinf] (qadam 2%)."""
    rows = []
    for clay in range(0, 101, 2):
        for sand in range(0, 101 - clay, 2):
            silt = 100 - clay - sand
            try:
                rows.append([clay, sand, silt, ekin_tavsiya.usda_sinf(qum=sand, chang=silt, gil=clay)])
            except ValueError:
                pass  # uchburchakda aniqlanmagan nuqta (JS ham default beradi) - solishtirilmaydi
    return rows


def test_frontend_behavior_suite(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node o'rnatilmagan - frontend testlari o'tkazib yuborildi")

    expected = tmp_path / "texture_expected.json"
    expected.write_text(json.dumps(_texture_rows()), encoding="utf-8")

    env = dict(os.environ, TEXTURE_EXPECTED=str(expected))
    proc = subprocess.run(
        [node, NODE_SUITE], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120
    )
    assert proc.returncode == 0, "Node frontend testlari yiqildi:\n" + proc.stdout + proc.stderr
    assert "o'tkazib yuborildi" not in proc.stdout, "tekstura tengligi testi o'tkazib yuborilgan:\n" + proc.stdout


def test_dom_contract_every_js_element_id_exists_in_html():
    """app.js dagi har bir getElementById("x") uchun index.html da id="x" bo'lishi kerak."""
    with open(os.path.join(ROOT, "static", "js", "app.js"), encoding="utf-8") as f:
        js = f.read()
    with open(os.path.join(ROOT, "static", "index.html"), encoding="utf-8") as f:
        html = f.read()
    used = set(re.findall(r'getElementById\("([^"]+)"\)', js))
    defined = set(re.findall(r'\bid="([^"]+)"', html))
    assert used, "app.js da getElementById topilmadi - regex eskirgan bo'lishi mumkin"
    assert sorted(used - defined) == []
