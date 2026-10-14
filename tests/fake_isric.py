"""
Fake ISRIC helper for testing.
SoilGrids units:
  pH: pH*10 (e.g. 78 -> 7.8)
  soc: dg/kg (e.g. 120 -> 12.0 g/kg)
  clay, sand, silt: g/kg (e.g. 200 -> 20.0%)
  nitrogen: cg/kg (e.g. 100 -> 1.00 g/kg)
  cec: mmol(c)/kg (e.g. 180 -> 18.0 cmol(+)/kg)
  bdod: cg/cm3 (e.g. 130 -> 1.30 g/cm3)
"""

from typing import Dict, Any, Optional

DEPTHS = ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"]

DEFAULT_MEANS = {
    "phh2o": 78,       # 7.8 pH
    "soc": 120,        # 12.0 g/kg
    "clay": 200,       # 20.0%
    "sand": 400,       # 40.0%
    "silt": 400,       # 40.0%
    "nitrogen": 100,   # 1.00 g/kg
    "cec": 180,        # 18.0 cmol(+)/kg
    "bdod": 130,       # 1.30 g/cm3
}


def build_fake_isric_response(
    null_values: Optional[Dict[str, list]] = None,
    overrides: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Soxta ISRIC SoilGrids v2.0 REST API javobini hosil qiladi.
    null_values: masalan {"phh2o": ["60-100cm"]} -> phh2o uchun 60-100cm da mean=None bo'ladi.
    overrides: masalan {"phh2o": {"0-5cm": 83}} -> pH qiymatini o'zgartirish.
    """
    null_values = null_values or {}
    overrides = overrides or {}

    layers = []
    for prop, default_val in DEFAULT_MEANS.items():
        depths_list = []
        for d in DEPTHS:
            if prop in null_values and d in null_values[prop]:
                val = None
            elif prop in overrides and d in overrides[prop]:
                val = overrides[prop][d]
            else:
                val = default_val

            depths_list.append({
                "label": d,
                "values": {
                    "mean": val
                }
            })

        layers.append({
            "name": prop,
            "unit_measure": {
                "target_units": "standard"
            },
            "depths": depths_list
        })

    return {
        "properties": {
            "layers": layers
        }
    }
