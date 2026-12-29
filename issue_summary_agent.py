def generate_issue_summary(
    contrast_findings,
    layout_findings
):

    high_priority = 0
    medium_priority = 0

    for item in contrast_findings:

        status = item.get("Contrast Status", "")

        if status == "Potential low contrast":
            high_priority += 1

        elif status in [
            "Unable to estimate",
            "Estimated ratio 3:1 to 4.49:1"
        ]:
            medium_priority += 1

    layout_issues = len(layout_findings)

    return {
        "High Priority": high_priority,
        "Medium Priority": medium_priority,
        "Layout Issues": layout_issues,
        "Total Issues": (
            high_priority
            + medium_priority
            + layout_issues
        )
    }