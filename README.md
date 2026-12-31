# VisionAccess AI

### Agentic AI-Powered Visual Accessibility Auditor

🚀 **Live Demo:** 
https://visionaccess-ai-matrcqvw5wgtqdeob5ilai.streamlit.app/

📂 **GitHub Repository:**
https://github.com/suuhi2679/VisionAccess-AI


## Project Overview

VisionAccess AI is an AI-powered visual accessibility auditing application that analyzes website screenshots and identifies potential visual accessibility issues.

It uses a multi-agent workflow to detect issues, classify their severity, explain their impact, and provide recommendations for improvement.

## Key Features

- Website screenshot analysis
- Multi-page same-origin public website scanning (bounded to 10 pages)
- axe-core automated accessibility rules with WCAG tags and rule guidance
- Limited keyboard Tab-focus sampling on the first scanned page
- OCR-based text extraction using EasyOCR
- Visual contrast estimation
- Layout and text-overlap detection
- Severity classification
- AI-generated explanations and recommendations
- Accessibility score estimation
- Interactive AI chatbot
- Audit insights dashboard
- Permanent audit history using SQLite
- PDF and CSV report generation
- Annotated screenshot export
- Image enhancement suggestions

## Agentic AI Workflow

The project uses specialized agents:

1. Layout Agent
2. Contrast Agent
3. Severity Agent
4. Explanation Agent
5. Recommendation Agent
6. Improvement Agent
7. Accessibility Score Agent
8. Issue Summary Agent
9. QA Agent
10. Report Agent
11. Audit Insights Agent
12. Chatbot Agent

## Technologies Used

- Python
- Streamlit
- EasyOCR
- OpenCV
- NumPy
- Pandas
- Plotly
- Pillow
- SQLite
- Google Gemini API
- ReportLab

## Project Structure

```text
VisionAccess-AI-Project/
│
├── app.py
├── agentic_workflow.py
├── layout_agent.py
├── contrast_agent.py
├── severity_agent.py
├── explanation_agent.py
├── recommendation_agent.py
├── improvement_agent.py
├── accessibility_score_agent.py
├── issue_summary_agent.py
├── qa_agent.py
├── report_agent.py
├── audit_insights_agent.py
├── chatbot_agent.py
├── image_improvement_agent.py
├── export_agent.py
├── audit_database.py
├── requirements.txt
├── .env
└── visionaccess_history.db
```

## Installation

1. Clone or download the project.
2. Open the project directory.
3. Create and activate a virtual environment.
4. Install dependencies:

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

5. Configure your Gemini API key in a local `.env` file:

```text
GEMINI_API_KEY=your_api_key_here
```

Never upload your actual API key to GitHub.

## Run the Application

```bash
python -m streamlit run app.py
```

## Database

SQLite stores audit history and summary information locally, allowing previous audit records to remain available after restarting the application.

## Important Limitations

The application provides preliminary screenshot-based accessibility checks. Its contrast and layout findings are heuristic estimates, and its accessibility score is project-specific.

The website scanner uses axe-core and selected structural checks, plus a limited Tab-key focus sample. Automated checks do not prove complete WCAG conformance and cannot fully assess screen-reader behavior, all keyboard interactions, dynamic states, or every user journey. Manually review findings.

## Future Enhancements

- Improved visual analysis accuracy
- More advanced AI-powered recommendations
- Expanded accessibility testing
- Cloud deployment
- Additional automated testing

## Conclusion

VisionAccess AI demonstrates how a coordinated multi-agent architecture can support visual accessibility analysis, explain potential issues, and generate actionable recommendations through an interactive dashboard.

![alt text](image.png)


## Project Status

Successfully deployed on Streamlit Community Cloud.
