
import pandas as pd


def generate_export_files(
    ocr_results,
    layout_findings,
    contrast_findings,
    severity_findings,
    recommendation_findings,
    improvement_findings,
    final_report,
    qa_result
):

    export_files = {}

    # ==========================================
    # 1. OCR RESULTS
    # ==========================================

    ocr_data = []

    for box, text, confidence in ocr_results:
        ocr_data.append({
            "Text": text,
            "Confidence": round(float(confidence), 3),
            "Bounding Box": str(box)
        })

    export_files["ocr_results.csv"] = pd.DataFrame(
        ocr_data,
        columns=["Text", "Confidence", "Bounding Box"]
    ).to_csv(index=False)

    # ==========================================
    # 2. LAYOUT FINDINGS
    # ==========================================

    export_files["layout_findings.csv"] = pd.DataFrame(
        layout_findings
    ).to_csv(index=False)

    # ==========================================
    # 3. CONTRAST FINDINGS
    # ==========================================

    export_files["contrast_findings.csv"] = pd.DataFrame(
        contrast_findings
    ).to_csv(index=False)

    # ==========================================
    # 4. SEVERITY FINDINGS
    # ==========================================

    export_files["severity_findings.csv"] = pd.DataFrame(
        severity_findings
    ).to_csv(index=False)

    # ==========================================
    # 5. RECOMMENDATIONS
    # ==========================================

    export_files["recommendations.csv"] = pd.DataFrame(
        recommendation_findings
    ).to_csv(index=False)

    # ==========================================
    # 6. IMPROVEMENTS
    # ==========================================

    export_files["improvements.csv"] = pd.DataFrame(
        improvement_findings
    ).to_csv(index=False)

    # ==========================================
    # 7. QA RESULTS
    # ==========================================

    qa_findings = qa_result.get("QA Findings", [])

    export_files["qa_results.csv"] = pd.DataFrame(
        qa_findings
    ).to_csv(index=False)

    # ==========================================
    # 8. QA SUMMARY
    # ==========================================

    qa_summary = [{
        "QA Status": qa_result.get("QA Status", "Unknown"),
        "Total QA Issues": qa_result.get("Total QA Issues", 0)
    }]

    export_files["qa_summary.csv"] = pd.DataFrame(
        qa_summary
    ).to_csv(index=False)

    # ==========================================
    # 9. FINAL REPORT
    # ==========================================

    report_data = [
        {"Metric": key, "Value": value}
        for key, value in final_report.items()
    ]

    export_files["final_report.csv"] = pd.DataFrame(
        report_data
    ).to_csv(index=False)

    return export_files
