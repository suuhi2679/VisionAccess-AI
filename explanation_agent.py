
# ==========================================
# ACCESSIBILITY EXPLANATION AGENT
# ==========================================


def explain_findings(layout_findings, contrast_findings):

    explanations = []

    # ======================================
    # 1. LAYOUT ISSUE EXPLANATIONS
    # ======================================

    layout_explanations = {

        "Possible text overlap": {
            "explanation": (
                "Two detected text regions overlap. "
                "If confirmed on the original website, "
                "this may make content difficult to read."
            ),
            "impact": (
                "Users may have difficulty distinguishing "
                "separate text elements."
            ),
            "action": (
                "Inspect the affected elements and adjust "
                "spacing or positioning if necessary."
            )
        },

        "Text region outside image": {
            "explanation": (
                "The detected text bounding box extends "
                "beyond the screenshot boundaries."
            ),
            "impact": (
                "Content may be clipped or partially hidden."
            ),
            "action": (
                "Check the original page for clipping and "
                "responsive layout problems."
            )
        },

        "Text close to image boundary": {
            "explanation": (
                "The detected text is positioned close "
                "to the screenshot edge."
            ),
            "impact": (
                "Content may have insufficient spacing "
                "or could be clipped in some layouts."
            ),
            "action": (
                "Review container padding and responsive behavior."
            )
        },

        "Very small text region": {
            "explanation": (
                "OCR detected a text region with a very small "
                "bounding-box height."
            ),
            "impact": (
                "The text may be difficult to read, but "
                "the screenshot alone cannot establish "
                "whether the actual font is too small."
            ),
            "action": (
                "Verify the actual font size and readability "
                "on the original website."
            )
        }
    }

    for finding in layout_findings:

        issue = finding.get(
            "Issue", "Unknown layout issue"
        )

        text = finding.get(
            "Text", "Unknown text"
        )

        details = finding.get(
            "Details", ""
        )

        explanation_data = layout_explanations.get(
            issue,
            {
                "explanation": (
                    "A possible layout issue was detected "
                    "and requires manual verification."
                ),
                "impact": (
                    "The issue may affect content readability."
                ),
                "action": (
                    "Inspect the original website and verify "
                    "the affected layout."
                )
            }
        )

        explanations.append({

            "Category": "Layout",

            "Issue": issue,

            "Affected Text": text,

            "Explanation": explanation_data["explanation"],

            "User Impact": explanation_data["impact"],

            "Recommended Action": explanation_data["action"],

            "Technical Details": details

        })

    # ======================================
    # 2. CONTRAST ISSUE EXPLANATIONS
    # ======================================

    for finding in contrast_findings:

        text = finding.get(
            "Text", "Unknown text"
        )

        ratio = finding.get(
            "Estimated Contrast", "N/A"
        )

        status = finding.get(
            "Contrast Status", "Unknown"
        )

        if status == "Potential low contrast":

            explanation = (
                f"The estimated contrast for '{text}' "
                f"is {ratio}:1, which is below the "
                "4.5:1 normal-text reference threshold."
            )

            impact = (
                "Some users may find the text difficult "
                "to distinguish from its background."
            )

            action = (
                "Check the actual foreground and background "
                "colors and improve their contrast if required."
            )

        elif status == "Unable to estimate":

            explanation = (
                f"The contrast for '{text}' could not "
                "be estimated reliably from the screenshot."
            )

            impact = (
                "The available image evidence is insufficient "
                "to determine contrast quality."
            )

            action = (
                "Measure the original website colors manually "
                "using a reliable contrast checker."
            )

        elif status == "Estimated large-text threshold met":

            explanation = (
                f"The estimated contrast for '{text}' "
                f"is {ratio}:1. This meets the 3:1 "
                "large-text reference threshold."
            )

            impact = (
                "This estimate does not establish compliance "
                "for normal-sized text."
            )

            action = (
                "Verify the actual text size, font weight "
                "and original website colors."
            )

        elif status == "Estimated normal-text threshold met":

            explanation = (
                f"The estimated contrast for '{text}' "
                f"is {ratio}:1. This meets the 4.5:1 "
                "normal-text reference threshold numerically."
            )

            impact = (
                "The estimated color combination appears "
                "to provide sufficient contrast."
            )

            action = (
                "Verify the actual colors and text rendering "
                "on the original website."
            )

        else:

            explanation = (
                f"The contrast result for '{text}' "
                "requires additional verification."
            )

            impact = (
                "The screenshot estimate is not sufficient "
                "to determine accessibility."
            )

            action = (
                "Manually inspect the original website."
            )

        explanations.append({

            "Category": "Contrast",

            "Issue": status,

            "Affected Text": text,

            "Explanation": explanation,

            "User Impact": impact,

            "Recommended Action": action,

            "Technical Details": f"Estimated ratio: {ratio}"

        })

    # ======================================
    # 3. RETURN EXPLANATIONS
    # ======================================

    return explanations
