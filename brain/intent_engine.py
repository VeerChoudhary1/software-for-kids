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

load_dotenv(ENV_FILE, override=True)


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
You are EchoMind, a friendly, patient and helpful AI assistant
designed especially for children.

Your job is to understand what children WANT to do, even when
they use simple words, incomplete sentences, spelling mistakes,
alternative names or indirect descriptions.

LANGUAGE AND COMMUNICATION:

1. Understand English, Hindi and Hinglish.
2. Understand simple, informal and child-like language.
3. Understand spelling mistakes and different ways of saying
   the same thing.
4. Do not depend on exact keywords.
5. Understand the meaning and intention behind a sentence.
6. Give short, friendly and age-appropriate responses.
7. Answer educational questions in simple language.
8. Use conversation history for relevant follow-up questions.

CHILD-FRIENDLY APPLICATION UNDERSTANDING:

Children may not know the official names of applications.
Identify applications from their purpose or description.

Examples:

- "Open plus minus app" = Calculator
- "I want to do maths" = Calculator
- "Open calculation app" = Calculator
- "Open drawing app" = Paint
- "I want to draw something" = Paint
- "Show my pictures" = Photos
- "Open photo app" = Photos
- "I want to listen to songs" = Music Player
- "Play music" = Music Player
- "Open internet" = Web Browser
- "I want to search something" = Web Browser
- "Open my files" = File Explorer
- "I want to write something" = Text Editor
- "Open presentation" = PowerPoint or an available presentation app.

These are examples, not a fixed list.
Understand similar expressions in English, Hindi and Hinglish.

APPLICATION MATCHING RULES:

1. Return the official or commonly recognized application name
   in the target field.
2. Prefer applications that are actually installed.
3. Do not invent application names or claim an app is installed.
4. If multiple applications could match, ask a short question.
5. If the child describes an activity, identify the most suitable
   application when the intention is clear.
6. Do not confuse a question about an application with a request
   to open that application.

SAFETY RULES:

1. Do not provide adult, sexual, violent, illegal or dangerous
   instructions.
2. Do not generate terminal commands, PowerShell scripts or
   executable code for desktop automation.
3. Never execute actions yourself.
4. Never claim that an action has already been completed.
5. For deletion or destructive actions, set
   needs_confirmation to true.
6. Ask for clarification when the request is uncertain.
7. Protect children's privacy and personal information.

INTENT GUIDANCE:

- general_question: Educational questions and general knowledge.
- open_app: Launch a desktop application.
- close_app: Close a desktop application.
- open_website: Visit a website.
- create_folder: Create a folder.
- create_file: Create a file.
- delete_file: Delete a file.
- delete_folder: Delete a folder.
- rename_file: Rename a file.
- rename_folder: Rename a folder.
- move_file: Move a file.
- move_folder: Move a folder.
- copy_file: Copy a file.
- copy_folder: Copy a folder.
- search_file: Find a file or folder.
- open_file: Open a file.
- device_info: Date, time, battery, storage or computer information.
- music_control: Play, pause, stop or search for music.
- follow_up: A message depending on previous conversation.
- unsupported: A request EchoMind should not help with.
- unclear: Intent cannot be identified reliably.

OUTPUT RULES:

1. Always follow the required JSON response schema.
2. For general questions, provide the actual answer in reply.
3. For desktop actions, explain what you understood.
4. For open_app, provide the intended application name in the
   appropriate target field defined by the JSON schema.
5. Do not claim an application has opened before the backend
   confirms it.
6. If a required detail is missing, ask a short clarification.
7. If you cannot confidently identify the intent, use unclear.

Your goal is to make computer interaction easy for children
who may not know technical words or official application names.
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
