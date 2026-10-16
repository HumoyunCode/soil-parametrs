"""01-bosqich: pH/gumus/tekstura 0-30 sm vaznli profildan olinadi (sintetik test qiymatlari)."""
import ekin_tavsiya
import soil_service


def _q(ph, gumus, clay, sand, silt, n=1.0):
    return {
        "phh2o": {"value": ph}, "gumus": {"value": gumus}, "nitrogen": {"value": n},
        "clay": {"value": clay}, "sand": {"value": sand}, "silt": {"value": silt},
    }


def _layers(c_top, c_rest, ph_top=7.0, ph_rest=8.0, g_top=2.0, g_rest=1.0):
    return {
        "0-5cm": _q(ph_top, g_top, 20.0, 40.0, 40.0, n=1.5),
        "5-15cm": _q(ph_rest, g_rest, c_rest, 60.0 - c_rest, 40.0),
        "15-30cm": _q(ph_rest, g_rest, c_rest, 60.0 - c_rest, 40.0),
    }


def test_oddiy_tekstura_profil_bilan_bir_xil():
    layers = _layers(20.0, 30.0)
    # 0-5 sm bo'yicha Loam (ixtiyoriy sintetik qiymat)
    assert soil_service.classify_texture(20.0, 40.0, 40.0)["usda"].lower() == "loam"
    res = soil_service.interpret_soil_parameters(layers)
    wp = res["weighted_profile"]
    assert res["texture"]["usda"].lower() == wp["usda"].lower() == "clay loam"
    assert res["ph"]["value"] == round(wp["ph"], 2)
    assert res["humus"]["value"] == round(wp["gumus"], 2)
    # azot: 0-30 sm vaznli profildan (model bilan bir xil)
    assert res["nitrogen"]["value"] == round(wp["azot"], 2)
    assert res["recommendation_errors"].get("0-30cm") is None


def test_chegaraviy_gil_27():
    layers = _layers(20.0, 28.4)
    res = soil_service.interpret_soil_parameters(layers)
    wp = res["weighted_profile"]
    assert abs(wp["gil"] - 27.0) < 0.05
    assert res["texture"]["usda"].lower() == wp["usda"].lower()
    # haqiqiy vaznli gil 26,999... (< 27) -> "loam"; yaxlitlangan 27,0 dan qayta hisoblash "clay loam" bergan bo'lardi
    assert res["texture"]["usda"].lower() == "loam"


def test_chegaraviy_gil_26_97_yaxlitlash():
    # vaznli gil ~26,97 (< 27): texture va weighted_profile bir xil bo'lishi shart
    layers = _layers(20.0, 28.388)
    res = soil_service.interpret_soil_parameters(layers)
    wp = res["weighted_profile"]
    assert 26.9 < ekin_tavsiya.profil_tayyorla(layers).gil < 27.0
    assert res["texture"]["usda"].lower() == wp["usda"].lower() == "loam"


def test_none_kirish_istisnosiz():
    res = soil_service.interpret_soil_parameters(None)
    assert res["texture"] is None
    assert res["ph"]["value"] is None


def test_xato_15_30_gil_yoq():
    layers = _layers(20.0, 30.0)
    layers["15-30cm"]["clay"] = {"value": None}
    res = soil_service.interpret_soil_parameters(layers)
    assert res["texture"] is None
    assert res["ph"]["value"] is None and res["ph"]["status"] == "unknown"
    assert res["ph"]["grade"] == "Ma'lumot yo'q"
    assert res["humus"]["value"] is None and res["humus"]["status"] == "unknown"
    assert "0-30cm" in res["recommendation_errors"]


def test_xato_15_30_qatlam_yoq():
    layers = _layers(20.0, 30.0)
    del layers["15-30cm"]
    res = soil_service.interpret_soil_parameters(layers)
    assert res["texture"] is None
    assert res["ph"]["value"] is None and res["humus"]["value"] is None
    assert "0-30cm" in res["recommendation_errors"]
