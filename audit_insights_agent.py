
# ==========================================
# AUDIT INSIGHTS AGENT
# ==========================================


def generate_audit_insights(
    layout_findings,
    contrast_findings,
    severity_findings,
    recommendation_findings,
    qa_result
):

    insights = []

    # ======================================
    # 1. TOTAL FINDINGS
    # ======================================

    total_layout = len(layout_findings)
    total_contrast = len(contrast_findings)

    total_findings = (
        total_layout + total_contrast
    )

    insights.append({

        "Insight": "Total Accessibility Findings",

        "Details": (
            f"Detected {total_findings} potential findings: "
            f"{total_layout} layout findings and "
            f"{total_contrast} contrast findings."
        )

    })

    # ======================================
    # 2. CATEGORY DISTRIBUTION
    # ======================================

    if total_findings > 0:

        layout_percentage = round(
            total_layout / total_findings * 100, 1
        )

        contrast_percentage = round(
            total_contrast / total_findings * 100, 1
        )

    else:

        layout_percentage = 0
        contrast_percentage = 0

    insights.append({

        "Insight": "Issue Category Distribution",

        "Details": (
            f"Layout: {layout_percentage}% | "
            f"Contrast: {contrast_percentage}%."
        )

    })

    # ======================================
    # 3. SEVERITY ANALYSIS
    # ======================================

    severity_counts = {

        "High Priority": 0,
        "Needs Review": 0,
        "Manual Verification": 0

    }

    for finding in severity_findings:

        severity = finding.get("Severity")

        if severity in severity_counts:

            severity_counts[severity] += 1

    for severity, count in severity_counts.items():

        insights.append({

            "Insight": severity,

            "Details": (
                f"{count} findings received this classification."
            )

        })

    # ======================================
    # 4. COMMON LAYOUT ISSUES
    # ======================================

    issue_counts = {}

    for finding in layout_findings:

        issue = finding.get(
            "Issue", "Unknown issue"
        )

        issue_counts[issue] = (
            issue_counts.get(issue, 0) + 1
        )

    if issue_counts:

        most_common = max(
            issue_counts,
            key=issue_counts.get
        )

        insights.append({

            "Insight": "Most Common Layout Issue",

            "Details": (
                f"{most_common} appeared "
                f"{issue_counts[most_common]} times."
            )

        })

    # ======================================
    # 5. RECOMMENDATION ANALYSIS
    # ======================================

    insights.append({

        "Insight": "Recommendations Generated",

        "Details": (
            f"The recommendation agent generated "
            f"{len(recommendation_findings)} suggestions."
        )

    })

    # ======================================
    # 6. QA ANALYSIS
    # ======================================

    qa_status = qa_result.get(
        "QA Status", "Unknown"
    )

    qa_errors = qa_result.get(
        "Errors", 0
    )

    qa_warnings = qa_result.get(
        "Warnings", 0
    )

    insights.append({

        "Insight": "Quality Assurance Status",

        "Details": (
            f"Status: {qa_status}. "
            f"Errors: {qa_errors}. "
            f"Warnings: {qa_warnings}."
        )

    })

    # ======================================
    # 7. ACTIONABLE INSIGHT
    # ======================================

    if severity_counts["High Priority"] > 0:

        conclusion = (
            "Prioritize the findings classified as High Priority. "
            "Verify each issue on the original website before "
            "making changes."
        )

    elif total_findings > 0:

        conclusion = (
            "Review the detected contrast and layout findings. "
            "Manually verify them on the original website."
        )

    else:

        conclusion = (
            "No potential layout or contrast findings were detected. "
            "This does not establish full WCAG compliance."
        )

    if qa_errors > 0:

        conclusion += (
            " QA errors were detected. Resolve data validation "
            "problems before relying on the report."
        )

    insights.append({

        "Insight": "Overall Audit Insight",

        "Details": conclusion

    })

    return insights
