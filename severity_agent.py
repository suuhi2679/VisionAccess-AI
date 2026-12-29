
def classify_severity(layout_findings, contrast_findings):

    severity_findings = []

    # ======================================
    # 1. CLASSIFY LAYOUT FINDINGS
    # ======================================

    for finding in layout_findings:

        severity_findings.append({

            "Category": "Layout",

            "Affected Text": finding.get(
                "Text", "Unknown text"
            ),

            "Detected Issue": finding.get(
                "Issue", "Possible layout issue"
            ),

            "Severity": "Needs Review",

            "Reason": (
                "Possible text-region overlap was detected. "
                "Verify the text positioning in the original website."
            ),

            "Recommended Action": (
                "Manually inspect the affected text regions "
                "and adjust spacing or positioning if necessary."
            )
        })

    # ======================================
    # 2. CLASSIFY CONTRAST FINDINGS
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

            severity = "High Priority"

            reason = (
                "The estimated contrast is below 3:1. "
                "This may indicate insufficient text contrast."
            )

            action = (
                "Review the foreground and background colors "
                "and verify the contrast using the actual website."
            )

        elif status == "Estimated ratio 3:1 to 4.49:1":

            severity = "Needs Review"

            reason = (
                "The estimated contrast is below 4.5:1. "
                "It may be insufficient for normal-sized text, "
                "although some large text can meet the 3:1 threshold."
            )

            action = (
                "Check the actual text size, weight and colors "
                "against the applicable WCAG contrast requirements."
            )

        elif status == "Unable to estimate":

            severity = "Manual Verification"

            reason = (
                "The system could not reliably estimate "
                "the text contrast from the screenshot."
            )

            action = (
                "Measure the text and background colors "
                "using the original website."
            )

        else:

            severity = "Meets Estimated Threshold"

            reason = (
                "The estimated contrast is at least 4.5:1. "
                "This meets the numerical threshold for normal-sized "
                "text, subject to accurate measurement."
            )

            action = (
                "Retain the current colors and verify the result "
                "against the original website."
            )

        severity_findings.append({

            "Category": "Contrast",

            "Affected Text": text,

            "Detected Issue": status,

            "Estimated Contrast": ratio,

            "Severity": severity,

            "Reason": reason,

            "Recommended Action": action
        })

    # ======================================
    # 3. RETURN CLASSIFIED FINDINGS
    # ======================================

    return severity_findings
