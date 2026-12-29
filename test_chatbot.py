
from chatbot_agent import ask_accessibility_assistant

test_context = {
    "contrast_findings": [
        {
            "Text": "Welcome",
            "Estimated Contrast": 2.5,
            "Contrast Status": "Potential low contrast"
        }
    ],
    "layout_findings": [
        {
            "Issue": "Possible text overlap",
            "Text": "Welcome / Home"
        }
    ]
}

question = "What are the major accessibility problems?"

print("Connecting to VisionAccess AI chatbot...")

answer = ask_accessibility_assistant(
    question,
    test_context
)

print("\nVISIONACCESS AI CHATBOT RESPONSE\n")
print(answer)
