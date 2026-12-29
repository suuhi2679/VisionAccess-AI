
# ==========================================
# AGENT 7: ACCESSIBILITY RECOMMENDATION AGENT
# ==========================================


def generate_recommendations(severity_findings):

    recommendations = []

    recommendation_rules = {

        "Contrast": {
            "Potential low contrast": (
                "Increase the difference between foreground "
                "and background colors. Verify the actual "
                "colors against WCAG contrast requirements."
            ),
            "Unable to estimate": (
                "Manually inspect the original website colors. "
                "The screenshot does not provide enough evidence "
                "for a reliable contrast estimate."
            ),
        },

        "Layout": {
            "Possible text overlap": (
                "Inspect the affected text elements. Adjust "
                "margins, padding, line spacing or positioning "
                "if an actual overlap is confirmed."
            ),
            "Text region outside image": (
                "Check whether the content is clipped or positioned "
                "outside its visible container. Correct the container "
                "dimensions and responsive layout if necessary."
            ),
            "Text close to image boundary": (
                "Check the text container's padding and responsive "
                "behavior. Ensure content remains visible at "
                "different screen sizes."
            ),
            "Very small text region": (
                "Verify the actual font size and readability "
                "on the original website. Do not assume that "
                "a small OCR region proves an accessibility failure."
            ),
        }
    }

    for finding in severity_findings:

        category = finding.get(
            "Category", "Unknown"
        )

        text = finding.get(
            "Affected Text", "Unknown text"
        )

        severity = finding.get(
            "Severity", "Needs Review"
        )

        issue = finding.get(
            "Detected Issue", "Unknown issue"
        )

        # Find issue-specific recommendation

        category_rules = recommendation_rules.get(
            category, {}
        )

        recommendation = category_rules.get(issue)

        # Fallback recommendations

        if recommendation is None:

            if category == "Contrast":

                recommendation = (
                    "Review the foreground and background "
                    "colors on the original website and verify "
                    "the applicable WCAG contrast threshold."
                )

            elif category == "Layout":

                recommendation = (
                    "Inspect the affected layout element and "
                    "verify whether the detected issue affects "
                    "content visibility or readability."
                )

            else:

                recommendation = (
                    "Manually inspect this finding on the "
                    "original website and apply an appropriate "
                    "accessibility improvement."
                )

        # Suggested action based on priority

        if severity == "High Priority":

            action = (
                "Prioritize manual verification and correction."
            )

        elif severity == "Needs Review":

            action = (
                "Review the affected element and verify the finding."
            )

        elif severity == "Manual Verification":

            action = (
                "Collect additional evidence from the original website."
            )

        else:

            action = (
                "Keep the element under routine accessibility review."
            )

        recommendations.append({

            "Category": category,

            "Affected Text": text,

            "Detected Issue": issue,

            "Priority": severity,

            "Recommendation": recommendation,

            "Suggested Action": action

        })

    return recommendations
