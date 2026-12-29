
from typing import TypedDict, Any

import cv2
import numpy as np

from langgraph.graph import StateGraph, START, END

from layout_agent import analyze_layout
from contrast_agent import analyze_contrast
from explanation_agent import explain_findings
from severity_agent import classify_severity
from recommendation_agent import generate_recommendations
from report_agent import generate_final_report
from improvement_agent import generate_improvements
from export_agent import generate_export_files
from qa_agent import validate_accessibility_results
from audit_insights_agent import generate_audit_insights


# ==========================================
# WORKFLOW STATE
# ==========================================

class WorkflowState(TypedDict):

    image: Any
    reader: Any

    candidate_results: list
    best_results: list
    best_confidence: float

    ocr_results: list
    layout_findings: list
    contrast_findings: list
    explanation_findings: list
    severity_findings: list
    recommendation_findings: list
    improvement_findings: list
    audit_insights: list

    qa_result: dict
    final_report: dict
    export_files: dict

    average_confidence: float
    retry_count: int
    should_retry: bool


# ==========================================
# AGENT 1: OCR AGENT
# ==========================================

def ocr_agent(state: WorkflowState):

    image = state["image"]
    reader = state["reader"]
    retry_count = state["retry_count"]

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_RGB2GRAY
    )

    if retry_count == 0:

        processed_image = gray

    else:

        _, processed_image = cv2.threshold(
            gray,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

    results = reader.readtext(
        processed_image,
        paragraph=False
    )

    print(f"OCR attempt: {retry_count + 1}")

    return {
        "candidate_results": results
    }


# ==========================================
# AGENT 2: VERIFICATION AGENT
# ==========================================

def verification_agent(state: WorkflowState):

    candidate_results = state["candidate_results"]

    if candidate_results:

        candidate_confidence = float(
            np.mean([
                item[2]
                for item in candidate_results
            ])
        )

    else:

        candidate_confidence = 0.0

    best_results = state["best_results"]
    best_confidence = state["best_confidence"]

    if candidate_confidence > best_confidence:

        best_results = candidate_results
        best_confidence = candidate_confidence

    retry_count = state["retry_count"]

    should_retry = (
        best_confidence < 0.60
        and retry_count < 2
    )

    return {
        "best_results": best_results,
        "best_confidence": best_confidence,
        "ocr_results": best_results,
        "average_confidence": best_confidence,
        "should_retry": should_retry,
        "retry_count": retry_count + 1 if should_retry else retry_count
    }


# ==========================================
# AGENT 3: LAYOUT AGENT
# ==========================================

def layout_agent(state: WorkflowState):

    results = state["ocr_results"]
    image = state["image"]

    findings = analyze_layout(
        results,
        image.shape[1],
        image.shape[0]
    )

    print("Layout analysis completed.")

    return {
        "layout_findings": findings
    }


# ==========================================
# AGENT 4: CONTRAST AGENT
# ==========================================

def contrast_agent(state: WorkflowState):

    results = state["ocr_results"]
    image = state["image"]

    findings = analyze_contrast(
        results,
        image
    )

    print("Contrast analysis completed.")

    return {
        "contrast_findings": findings
    }


# ==========================================
# AGENT 5: EXPLANATION AGENT
# ==========================================

def explanation_agent(state: WorkflowState):

    explanations = explain_findings(
        state["layout_findings"],
        state["contrast_findings"]
    )

    print("Explanation analysis completed.")

    return {
        "explanation_findings": explanations
    }


# ==========================================
# AGENT 6: SEVERITY AGENT
# ==========================================

def severity_agent(state: WorkflowState):

    severity_results = classify_severity(
        state["layout_findings"],
        state["contrast_findings"]
    )

    print("Severity Classification completed.")

    return {
        "severity_findings": severity_results
    }


# ==========================================
# AGENT 7: RECOMMENDATION AGENT
# ==========================================

def recommendation_agent(state: WorkflowState):

    recommendations = generate_recommendations(
        state["severity_findings"]
    )

    print("Recommendation analysis completed.")

    return {
        "recommendation_findings": recommendations
    }


# ==========================================
# AGENT 9: IMPROVEMENT AGENT
# ==========================================

def improvement_agent(state: WorkflowState):

    improvements = generate_improvements(
        state["severity_findings"],
        state["recommendation_findings"]
    )

    print("Improvement analysis completed.")

    return {
        "improvement_findings": improvements
    }


# ==========================================
# AGENT 11: QUALITY ASSURANCE AGENT
# ==========================================

def qa_agent(state: WorkflowState):

    qa_result = validate_accessibility_results(
        state["ocr_results"],
        state["layout_findings"],
        state["contrast_findings"],
        state["severity_findings"],
        state["recommendation_findings"],
        state["improvement_findings"]
    )

    print("Quality Assurance completed.")

    return {
        "qa_result": qa_result
    }


# ==========================================
# AGENT 8: REPORT GENERATION AGENT
# ==========================================

def report_generation_agent(state: WorkflowState):

    report = generate_final_report(
        state["ocr_results"],
        state["layout_findings"],
        state["contrast_findings"],
        state["severity_findings"],
        state["recommendation_findings"]
    )

    print("Final report generated.")

    return {
        "final_report": report
    }
def audit_insights_agent(state: WorkflowState):

    audit_insights = generate_audit_insights(
        state["layout_findings"],
        state["contrast_findings"],
        state["severity_findings"],
        state["recommendation_findings"],
        state["qa_result"]
    )

    return {
        "audit_insights": audit_insights
    }


# ==========================================
# AGENT 10: EXPORT AGENT
# ==========================================

def export_agent(state: WorkflowState):

    export_files = generate_export_files(
        state["ocr_results"],
        state["layout_findings"],
        state["contrast_findings"],
        state["severity_findings"],
        state["recommendation_findings"],
        state["improvement_findings"],
        state["final_report"],
        state["qa_result"]
    )

    return {
        "export_files": export_files
    }


# ==========================================
# CONDITIONAL DECISION
# ==========================================

def decide_next_step(state: WorkflowState):

    if state["should_retry"]:

        return "retry_ocr"

    return "layout_analysis"


# ==========================================
# BUILD LANGGRAPH WORKFLOW
# ==========================================

workflow = StateGraph(WorkflowState)


# Register agents

workflow.add_node("ocr_agent", ocr_agent)

workflow.add_node(
    "verification_agent",
    verification_agent
)

workflow.add_node(
    "layout_agent",
    layout_agent
)

workflow.add_node(
    "contrast_agent",
    contrast_agent
)

workflow.add_node(
    "explanation_agent",
    explanation_agent
)

workflow.add_node(
    "severity_agent",
    severity_agent
)

workflow.add_node(
    "recommendation_agent",
    recommendation_agent
)

workflow.add_node(
    "improvement_agent",
    improvement_agent
)

workflow.add_node(
    "qa_agent",
    qa_agent
)

workflow.add_node(
    "report_generation_agent",
    report_generation_agent
)

workflow.add_node(
    "export_agent",
    export_agent
)
workflow.add_node(
    "audit_insights_agent",
    audit_insights_agent
)


# ==========================================
# WORKFLOW CONNECTIONS
# ==========================================

workflow.add_edge(
    START,
    "ocr_agent"
)

workflow.add_edge(
    "ocr_agent",
    "verification_agent"
)


# Conditional OCR retry

workflow.add_conditional_edges(
    "verification_agent",
    decide_next_step,
    {
        "retry_ocr": "ocr_agent",
        "layout_analysis": "layout_agent"
    }
)


# Analysis agents

workflow.add_edge(
    "layout_agent",
    "contrast_agent"
)

workflow.add_edge(
    "contrast_agent",
    "explanation_agent"
)

workflow.add_edge(
    "explanation_agent",
    "severity_agent"
)

workflow.add_edge(
    "severity_agent",
    "recommendation_agent"
)

workflow.add_edge(
    "recommendation_agent",
    "improvement_agent"
)

workflow.add_edge(
    "improvement_agent",
    "qa_agent"
)

workflow.add_edge("qa_agent", "audit_insights_agent")

workflow.add_edge(
    "audit_insights_agent",
    "report_generation_agent"

)

workflow.add_edge(
    "report_generation_agent",
    "export_agent"
)

workflow.add_edge(
    "export_agent",
    END
)


# ==========================================
# COMPILE WORKFLOW
# ==========================================

agentic_app = workflow.compile()


# ==========================================
# FUNCTION CALLED BY APP.PY
# ==========================================

def run_accessibility_workflow(image, reader):

    initial_state = {

        "image": image,
        "reader": reader,

        "candidate_results": [],
        "best_results": [],
        "best_confidence": 0.0,

        "ocr_results": [],
        "layout_findings": [],
        "contrast_findings": [],
        "explanation_findings": [],
        "severity_findings": [],
        "recommendation_findings": [],
        "improvement_findings": [],
        "audit_insights": [],

        "qa_result": {},
        "final_report": {},
        "export_files": {},

        "average_confidence": 0.0,
        "retry_count": 0,
        "should_retry": False
    }

    result = agentic_app.invoke(
        initial_state
    )

    print(
        "Workflow output keys:",
        list(result.keys())
    )

    return result
