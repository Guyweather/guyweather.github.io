"""FAO-56 reference coefficients, not locally calibrated crop profiles.
Table 12: https://www.fao.org/4/X0490e/x0490e0b.htm
Table 22: https://www.fao.org/4/X0490e/x0490e0e.htm
Season durations and effective rooting depths must be supplied locally.
"""
from crop_water import stage_coefficient
from math import isfinite

REFERENCE = {
    "cassava_first_year": (.30, .80, .30),
    "field_maize": (.30, 1.20, .35),
    "tomato": (.60, 1.15, .80),
    "cabbage": (.70, 1.05, .95),
}

def profile(crop_id, durations, p, coefficients=None):
    if coefficients is None:
        if crop_id not in REFERENCE:
            raise ValueError("Unknown crop: supply custom coefficients")
        coefficients = REFERENCE[crop_id]
    stage_coefficient(0, durations, coefficients)
    if not isfinite(p) or not 0 < p < 1:
        raise ValueError("Explicit depletion fraction required")
    return dict(crop_id=crop_id, durations=tuple(durations),
                coefficients=tuple(coefficients), p=p,
                source="FAO56 Table 12 reference" if crop_id in REFERENCE and tuple(coefficients)==REFERENCE[crop_id] else "custom",
                locally_calibrated=False)
