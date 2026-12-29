
# ==========================================
# AGENT 9: ACCESSIBILITY IMPROVEMENT AGENT
# ==========================================

def generate_improvements(
    severity_findings,
    recommendation_findings
):

    improvements = []

    for finding in severity_findings:

        category = finding.get("Category", "Unknown")

        text = finding.get(
            "Affected Text",
            "Unknown text"
        )

        severity = finding.get(
            "Severity",
            "Needs Review"
        )

        issue = finding.get(
            "Detected Issue",
            "Unknown issue"
        )

        # ==================================
        # CONTRAST IMPROVEMENTS
        # ==================================

        if category == "Contrast":

            improvement = {
                "Category": "Contrast",
                "Affected Text": text,
                "Priority": severity,
                "Detected Issue": issue,
                "Suggested Improvement": (
                    "Review the foreground and background colors. "
                    "Select a color combination that meets the "
                    "applicable WCAG contrast requirement."
                ),
                "Example CSS": (
                    "color: #FFFFFF;\n"
                    "background-color: #1F2937;"
                ),
                "Verification": (
                    "Measure the actual colors using a WCAG "
                    "contrast checker before applying the change."
                )
            }

        # ==================================
        # LAYOUT IMPROVEMENTS
        # ==================================

        elif category == "Layout":

            improvement = {
                "Category": "Layout",
                "Affected Text": text,
                "Priority": severity,
                "Detected Issue": issue,
                "Suggested Improvement": (
                    "Inspect the text positioning. If overlap "
                    "is confirmed, adjust spacing and layout."
                ),
                "Example CSS": (
                    "margin: 12px;\n"
                    "padding: 10px;\n"
                    "line-height: 1.5;"
                ),
                "Verification": (
                    "Check the original webpage at different "
                    "screen sizes to confirm the text is readable."
                )
            }

        else:

            improvement = {
                "Category": category,
                "Affected Text": text,
                "Priority": severity,
                "Detected Issue": issue,
                "Suggested Improvement": (
                    "Manually inspect this accessibility finding "
                    "and apply an appropriate correction."
                ),
                "Example CSS": "Manual review required.",
                "Verification": (
                    "Verify the correction on the original website."
                )
            }

        improvements.append(improvement)

    return improvements

