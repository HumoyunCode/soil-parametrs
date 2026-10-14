"""pytest sozlamalari: testlarni istalgan papkadan ishga tushirish mumkin."""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Testlar ichidagi nisbiy yo'llar (masalan "static/...") ildizga nisbatan ishlashi uchun
os.chdir(ROOT)

# Testlarda haqiqiy raster (files.isric.org) o'qilmaydi; raster testlari SOIL_BACKEND ni o'zi yoqadi
os.environ["SOIL_BACKEND"] = "rest"

import soil_service  # noqa: E402


@pytest.fixture(autouse=True)
def _clear_soil_cache_each_test():
    soil_service.clear_soil_cache()
    yield
    soil_service.clear_soil_cache()
