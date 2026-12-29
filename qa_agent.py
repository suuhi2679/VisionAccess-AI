
# ==========================================
# ACCESSIBILITY QUALITY ASSURANCE AGENT
# ==========================================


def validate_accessibility_results(
    ocr_results,
    layout_findings,
    contrast_findings,
    severity_findings,
    recommendation_findings,
    improvement_findings
):

    qa_findings = []

    # ======================================
    # 1. INPUT VALIDATION
    # ======================================

    datasets = {
        "OCR": ocr_results,
        "Layout": layout_findings,
        "Contrast": contrast_findings,
        "Severity": severity_findings,
        "Recommendation": recommendation_findings,
        "Improvement": improvement_findings
    }

    for category, data in datasets.items():

        if not isinstance(data, (list, tuple)):

            qa_findings.append({
                "Category": category,
                "Status": "Error",
                "Details": "Invalid result format. Expected a list."
            })

    if any(
        not isinstance(data, (list, tuple))
        for data in datasets.values()
    ):

        return {
            "QA Status": "Review Required",
            "Total QA Issues": len(qa_findings),
            "QA Findings": qa_findings,
            "Errors": len(qa_findings),
            "Warnings": 0
        }

    # ======================================
    # 2. OCR VALIDATION
    # ======================================

    if not ocr_results:

        qa_findings.append({
            "Category": "OCR",
            "Status": "Warning",
            "Details": "No text regions were detected."
        })

    for index, result in enumerate(ocr_results):

        if not isinstance(result, (list, tuple)) or len(result) != 3:

            qa_findings.append({
                "Category": "OCR",
                "Status": "Error",
                "Details": f"Invalid OCR result at position {index}."
            })
            continue

        box, text, confidence = result

        if not str(text).strip():

            qa_findings.append({
                "Category": "OCR",
                "Status": "Warning",
                "Details": f"Empty OCR text at position {index}."
            })

        try:

            confidence = float(confidence)

            if not 0 <= confidence <= 1:
                raise ValueError

        except (ValueError, TypeError):

            qa_findings.append({
                "Category": "OCR",
                "Status": "Error",
                "Details": f"Invalid OCR confidence at position {index}."
            })

    # ======================================
    # 3. LAYOUT VALIDATION
    # ======================================

    for finding in layout_findings:

        if not isinstance(finding, dict):

            qa_findings.append({
                "Category": "Layout",
                "Status": "Error",
                "Details": "Invalid layout finding format."
            })
            continue

        if not finding.get("Text"):

            qa_findings.append({
                "Category": "Layout",
                "Status": "Warning",
                "Details": "A layout finding has missing text information."
            })

        if not finding.get("Issue"):

            qa_findings.append({
                "Category": "Layout",
                "Status": "Warning",
                "Details": "A layout finding has no issue description."
            })

    # ======================================
    # 4. CONTRAST VALIDATION
    # ======================================

    for finding in contrast_findings:

        if not isinstance(finding, dict):

            qa_findings.append({
                "Category": "Contrast",
                "Status": "Error",
                "Details": "Invalid contrast finding format."
            })
            continue

        if "Estimated Contrast" not in finding:

            qa_findings.append({
                "Category": "Contrast",
                "Status": "Error",
                "Details": "Missing estimated contrast ratio."
            })

        else:

            ratio = finding["Estimated Contrast"]

            if ratio != "N/A":

                try:

                    ratio = float(ratio)

                    if not 1 <= ratio <= 21:
                        raise ValueError

                except (ValueError, TypeError):

                    qa_findings.append({
                        "Category": "Contrast",
                        "Status": "Error",
                        "Details": "Invalid contrast ratio."
                    })

        if not finding.get("Contrast Status"):

            qa_findings.append({
                "Category": "Contrast",
                "Status": "Warning",
                "Details": "Missing contrast classification."
            })

    # ======================================
    # 5. SEVERITY VALIDATION
    # ======================================

    for finding in severity_findings:

        if not isinstance(finding, dict):

            qa_findings.append({
                "Category": "Severity",
                "Status": "Error",
                "Details": "Invalid severity finding format."
            })
            continue

        if not finding.get("Severity"):

            qa_findings.append({
                "Category": "Severity",
                "Status": "Error",
                "Details": "Missing severity classification."
            })

    # ======================================
    # 6. RECOMMENDATION VALIDATION
    # ======================================

    for finding in recommendation_findings:

        if not isinstance(finding, dict):

            qa_findings.append({
                "Category": "Recommendation",
                "Status": "Error",
                "Details": "Invalid recommendation format."
            })
            continue

        if not finding.get("Recommendation"):

            qa_findings.append({
                "Category": "Recommendation",
                "Status": "Warning",
                "Details": "A recommendation is missing."
            })

    # ======================================
    # 7. IMPROVEMENT VALIDATION
    # ======================================

    for finding in improvement_findings:

        if not isinstance(finding, dict):

            qa_findings.append({
                "Category": "Improvement",
                "Status": "Error",
                "Details": "Invalid improvement format."
            })
            continue

        if not finding.get("Suggested Improvement"):

            qa_findings.append({
                "Category": "Improvement",
                "Status": "Warning",
                "Details": "An improvement suggestion is missing."
            })

    # ======================================
    # 8. DUPLICATE LAYOUT CHECK
    # ======================================

    seen = set()

    for finding in layout_findings:

        if not isinstance(finding, dict):
            continue

        key = (
            finding.get("Issue"),
            finding.get("Text")
        )

        if key in seen:

            qa_findings.append({
                "Category": "Layout",
                "Status": "Warning",
                "Details": "Duplicate layout finding detected."
            })

        seen.add(key)

    # ======================================
    # 9. QA SUMMARY
    # ======================================

    errors = sum(
        1 for item in qa_findings
        if item["Status"] == "Error"
    )

    warnings = sum(
        1 for item in qa_findings
        if item["Status"] == "Warning"
    )

    status = (
        "Passed"
        if errors == 0 and warnings == 0
        else "Review Required"
    )

    return {

        "QA Status": status,

        "Total QA Issues": len(qa_findings),

        "Errors": errors,

        "Warnings": warnings,

        "QA Findings": qa_findings

    }
