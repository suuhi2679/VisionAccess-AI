
def calculate_accessibility_score(
    contrast_findings,
    layout_findings
):

    # ======================================
    # 1. CONTRAST SCORING
    # ======================================

    contrast_score = 100

    if contrast_findings:

        total_contrast = len(contrast_findings)

        failed_contrast = sum(
            1
            for item in contrast_findings
            if item.get("Contrast Status")
            == "Potential low contrast"
        )

        unknown_contrast = sum(
            1
            for item in contrast_findings
            if item.get("Contrast Status")
            == "Unable to estimate"
        )

        # Unknown estimates are not treated as failures.
        if total_contrast - unknown_contrast > 0:

            evaluable = total_contrast - unknown_contrast

            contrast_score = round(
                (
                    (evaluable - failed_contrast)
                    / evaluable
                ) * 100
            )

    # ======================================
    # 2. LAYOUT SCORING
    # ======================================

    layout_score = 100

    if layout_findings:

        weights = {
            "Possible text overlap": 15,
            "Text region outside image": 20,
            "Text close to image boundary": 5,
            "Very small text region": 5
        }

        penalty = sum(
            weights.get(item.get("Issue"), 5)
            for item in layout_findings
        )

        layout_score = max(
            0,
            100 - penalty
        )

    # ======================================
    # 3. COMBINED SCORE
    # ======================================

    score = round(
        (contrast_score * 0.65)
        + (layout_score * 0.35)
    )

    score = max(0, min(100, score))

    # ======================================
    # 4. STATUS
    # ======================================

    if score >= 85:
        status = "Good"

    elif score >= 60:
        status = "Needs Improvement"

    else:
        status = "Poor"

    # ======================================
    # 5. RETURN RESULTS
    # ======================================

    return {

        "Score": score,

        "Status": status,

        "Contrast Score": contrast_score,

        "Layout Score": layout_score

    }
