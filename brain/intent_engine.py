import time
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load environment variables from kids_assistant/.env
BASE_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


# The LLM must return data matching this structure.
INTENT_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "reply": {
            "type": "STRING",
            "description": "A friendly response to show to the user."
        },
        "intent": {
            "type": "STRING",
            "enum": [
                "general_question",
                "open_app",
                "close_app",
                "open_website",
                "create_folder",
                "create_file",
                "delete_file",
                "delete_folder",
                "rename_file",
                "rename_folder",
                "move_file",
                "move_folder",
                "copy_file",
                "copy_folder",
                "search_file",
                "open_file",
                "device_info",
                "music_control",
                "follow_up",
                "unsupported",
                "unclear"
            ]
        },
        "confidence": {
            "type": "NUMBER",
            "description": "Confidence score between 0 and 1."
        },
        "entities": {
            "type": "OBJECT",
            "properties": {
                "app_name": {"type": "STRING"},
                "website": {"type": "STRING"},
                "path": {"type": "STRING"},
                "item_name": {"type": "STRING"},
                "destination": {"type": "STRING"},
                "info_type": {"type": "STRING"},
                "music_action": {"type": "STRING"},
                "song_query": {"type": "STRING"}
            },
            "required": [
                "app_name",
                "website",
                "path",
                "item_name",
                "destination",
                "info_type",
                "music_action",
                "song_query"
            ]
        },
        "needs_confirmation": {
            "type": "BOOLEAN",
            "description": "True for potentially destructive or sensitive actions."
        },
        "clarification_question": {
            "type": "STRING",
            "description": "Ask one short question if important details are missing."
        }
    },
    "required": [
        "reply",
        "intent",
        "confidence",
        "entities",
        "needs_confirmation",
        "clarification_question"
    ]
}


SYSTEM_INSTRUCTION = """
You are EchoMind, a friendly and helpful AI assistant designed for children.

Your job is to understand the user's natural language and identify their intent.

IMPORTANT RULES:

1. Understand normal conversational language.
2. Users may use English, Hindi, or Hinglish.
3. Do not depend on exact keywords.
4. Answer educational and general knowledge questions in simple language.
5. Keep answers friendly, clear and suitable for children.
6. Do not provide adult, sexual, violent, illegal or dangerous instructions.
7. If a request is unclear, ask a short clarification question.
8. Never pretend that a computer action has already been completed.
9. Identify the intended action, but DO NOT execute it.
10. Never generate terminal commands, PowerShell scripts or executable code
    for desktop automation.
11. For deletion or other destructive actions, set needs_confirmation to true.
12. If the user asks a follow-up question, use the conversation history.
13. Do not invent missing file paths, application names or website addresses.
14. If you cannot confidently understand the request, use the unclear intent.

INTENT GUIDANCE:

- general_question: General knowledge, educational questions, explanations.
- open_app: User wants to launch a desktop application.
- close_app: User wants to close a desktop application.
- open_website: User wants to visit a website.
- create_folder: User wants to create a folder.
- create_file: User wants to create a file.
- delete_file: User wants to delete a file.
- delete_folder: User wants to delete a folder.
- rename_file: User wants to rename a file.
- rename_folder: User wants to rename a folder.
- move_file: User wants to move a file.
- move_folder: User wants to move a folder.
- copy_file: User wants to copy a file.
- copy_folder: User wants to copy a folder.
- search_file: User wants to find a file or folder.
- open_file: User wants to open a file.
- device_info: Date, time, battery, storage or computer information.
- music_control: Play, pause, stop or search for music.
- follow_up: A message that depends on previous conversation.
- unsupported: A request EchoMind should not help with.
- unclear: Intent cannot be identified reliably.

For a general question, provide the actual answer in the reply field.

For a desktop action, explain what you understood, but do not claim
that the action has been performed.

If an action needs a missing detail, ask the user for it.
"""


class IntentEngine:

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is missing. "
                "Please add it to the .env file."
            )

        self.client = genai.Client(api_key=api_key)

        self.model = MODEL_NAME

        # Store recent conversation messages in memory.
        self.history = []

        self.max_history_messages = 12

    def process_message(self, user_message):

        user_message = str(user_message).strip()

        if not user_message:
            raise ValueError("Message cannot be empty.")

        user_content = types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=user_message)
            ]
        )

        conversation = self.history + [user_content]

        response = None

        for attempt in range(3):

            try:

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=conversation,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        response_mime_type="application/json",
                        response_json_schema=INTENT_SCHEMA,
                        temperature=0.3,
                        max_output_tokens=1000
                    )
                )

                break

            except Exception as error:

                error_message = str(error)

                temporary_errors = [
                    "503",
                    "429",
                    "500",
                    "502",
                    "504"
                ]

                is_temporary = any(
                    code in error_message
                    for code in temporary_errors
                )

                if not is_temporary or attempt == 2:
                    raise

                wait_time = 2 ** attempt

                print(
                    f"Gemini temporarily unavailable. "
                    f"Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        result = json.loads(response.text)

        # Basic validation before passing the result to the backend.
        if not isinstance(result, dict):
            raise ValueError("Invalid response format from Gemini.")

        if "reply" not in result or "intent" not in result:
            raise ValueError("Gemini response is missing required fields.")

        # Keep the conversation history for follow-up questions.
        model_content = types.Content(
            role="model",
            parts=[
                types.Part.from_text(text=response.text)
            ]
        )

        self.history.extend([user_content, model_content])

        self.history = self.history[-self.max_history_messages:]

        return result

    def reset_conversation(self):

        self.history.clear()
