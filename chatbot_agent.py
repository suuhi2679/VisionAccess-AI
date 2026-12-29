
import os
import json

from dotenv import load_dotenv
from google import genai

load_dotenv()


def ask_accessibility_assistant(
    user_question,
    audit_context,
    chat_history=None
):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return (
            "Gemini API key not found. "
            "Please configure GEMINI_API_KEY in your .env file."
        )

    try:

        client = genai.Client(api_key=api_key)

        context = json.dumps(
            audit_context,
            indent=2,
            default=str
        )

        history_text = ""

        if chat_history:

            for message in chat_history[-12:]:

                role = message.get("role", "user")
                content = message.get("content", "")

                history_text += (
                    f"\n{role.upper()}: {content}\n"
                )

        prompt = f"""
You are VisionAccess AI, an intelligent visual
accessibility audit assistant.

YOUR RESPONSIBILITIES:

1. Explain accessibility issues in simple language.
2. Answer questions using the provided audit results.
3. Remember previous messages in the conversation.
4. Understand follow-up questions such as:
   - Explain the first issue.
   - How can I fix it?
   - Which issue is more serious?
5. Provide practical suggestions and example CSS
   when relevant.
6. Prioritize serious accessibility concerns.
7. Never invent audit findings.

IMPORTANT RULES:

- Use the supplied audit results as your source.
- Clearly identify information that is unavailable.
- Do not claim that screenshot analysis verifies
  complete WCAG compliance.
- Explain that contrast estimates are heuristic.
- Keep answers organized and easy to understand.

CURRENT AUDIT RESULTS:

{context}

PREVIOUS CONVERSATION:

{history_text}

CURRENT USER QUESTION:

{user_question}

Provide a clear and helpful answer.
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        if response.text:

            return response.text

        return (
            "VisionAccess AI could not generate "
            "a response. Please try again."
        )

    except Exception as error:

        print("Gemini chatbot error:", error)

        return (
            "Unable to connect to the AI assistant. "
            "Please check your internet connection, "
            "API configuration and Gemini availability."
        )
