
# ==========================================
# AGENT 8: FINAL REPORT GENERATION AGENT
# ==========================================

def generate_final_report(
    ocr_results,
    layout_findings,
    contrast_findings,
    severity_findings,
    recommendation_findings
):

    total_ocr_texts = len(ocr_results)
    total_layout_issues = len(layout_findings)
    total_contrast_issues = len(contrast_findings)
    total_issues = total_layout_issues + total_contrast_issues

    high_priority = sum(
        1 for finding in severity_findings
        if finding.get("Severity") == "High Priority"
    )

    needs_review = sum(
        1 for finding in severity_findings
        if finding.get("Severity") == "Needs Review"
    )

    manual_verification = sum(
        1 for finding in severity_findings
        if finding.get("Severity") == "Manual Verification"
    )

    report = {
        "Project": "VisionAccess AI",
        "Report Title": "Visual Accessibility Audit Report",
        "Total OCR Texts": total_ocr_texts,
        "Total Layout Issues": total_layout_issues,
        "Total Contrast Findings": total_contrast_issues,
        "Total Detected Findings": total_issues,
        "High Priority": high_priority,
        "Needs Review": needs_review,
        "Manual Verification": manual_verification,
        "Total Recommendations": len(recommendation_findings),
        "Conclusion": (
            "The screenshot analysis is complete. "
            "Review the detected findings and recommendations "
            "and manually verify them on the original website."
        )
    }

    return report
