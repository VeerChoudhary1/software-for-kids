
from brain.intent_engine import IntentEngine

from automation.app_automation import WindowsAppAutomation
from automation.website_automation import WebsiteAutomation
from automation.file_manager import FileManager
from automation.system_info import SystemInfo
from automation.media_controller import MediaController

from speech.voice_assistant import VoiceAssistant


class AssistantAPI:

    def __init__(self):

        self.engine = None
        self.automation = None
        self.website_automation = None
        self.file_manager = None
        self.system_info = None
        self.media_controller = None
        self.voice = None

        self.pending_action = None

        try:

            self.engine = IntentEngine()

            self.automation = WindowsAppAutomation()

            self.website_automation = WebsiteAutomation()

            self.file_manager = FileManager()

            self.system_info = SystemInfo()

            self.media_controller = MediaController()

            self.voice = VoiceAssistant()

            print("Applications initialized successfully.")
            print("Website automation initialized successfully.")
            print("File manager initialized successfully.")
            print("System information initialized successfully.")
            print("Media controller initialized successfully.")
            print("Voice assistant initialized successfully.")

        except Exception as error:

            print("EchoMind initialization error:", repr(error))

    def get_status(self):

        modules = (
            self.engine,
            self.automation,
            self.website_automation,
            self.file_manager,
            self.system_info,
            self.media_controller,
            self.voice
        )

        if any(module is None for module in modules):

            return {
                "success": False,
                "message": "EchoMind could not initialize properly."
            }

        return {
            "success": True,
            "message": "EchoMind AI and automation are connected."
        }

    # ---------------------------------
    # DELETE CONFIRMATION
    # ---------------------------------

    def _handle_pending_confirmation(self, message):

        answer = message.lower().strip()

        yes_words = {
            "yes", "yeah", "yep", "haan", "han", "ha",
            "confirm", "proceed", "do it"
        }

        no_words = {
            "no", "nope", "nahi", "nahin",
            "cancel", "stop", "don't"
        }

        if answer in yes_words:

            action = self.pending_action

            self.pending_action = None

            if action["type"] == "delete":

                result = self.file_manager.delete_item(
                    action["path"]
                )

                return {
                    "success": result["success"],
                    "reply": result["message"],
                    "intent": "delete_item"
                }

        elif answer in no_words:

            self.pending_action = None

            return {
                "success": True,
                "reply": "Okay, I cancelled that action. Nothing was deleted.",
                "intent": "cancelled"
            }

        self.pending_action = None

        return None

    def _ask_delete_confirmation(self, path):

        try:

            target = self.file_manager.resolve_path(path)

            if not target.exists():

                return {
                    "success": False,
                    "reply": "I could not find that file or folder."
                }

            self.pending_action = {
                "type": "delete",
                "path": str(target)
            }

            return {
                "success": True,
                "reply": (
                    f"Are you sure you want to move "
                    f"'{target.name}' to the Recycle Bin? "
                    "Please say yes or no."
                ),
                "intent": "delete_confirmation"
            }

        except Exception as error:

            return {
                "success": False,
                "reply": f"I cannot delete that item: {error}"
            }

    # ---------------------------------
    # MUSIC CONTROL
    # ---------------------------------

    def _handle_music_control(self, entities):

        music_action = str(
            entities.get("music_action") or ""
        ).lower().strip()

        song_query = str(
            entities.get("song_query") or ""
        ).strip()

        # Handle common AI-generated action names.
        action_aliases = {

            "play_music": "play",
            "pause_music": "pause",
            "resume_music": "resume",

            "next_song": "next",
            "skip_song": "next",

            "previous_song": "previous",
            "prev_song": "previous",

            "increase_volume": "volume_up",
            "raise_volume": "volume_up",

            "decrease_volume": "volume_down",
            "lower_volume": "volume_down",

            "mute_volume": "mute",
            "unmute_volume": "unmute",

            "search": "search_song",
            "play_song": "search_song",
            "find_song": "search_song"
        }

        music_action = action_aliases.get(
            music_action,
            music_action
        )

        # If a song name is provided, search for that song.
        if song_query and music_action in {
            "play",
            "search",
            "search_song",
            "play_song"
        }:

            music_action = "search_song"

        if not music_action:

            return {
                "success": True,
                "reply": (
                    "What would you like me to do? "
                    "You can ask me to play, pause, skip a song, "
                    "change volume, or search for music."
                ),
                "intent": "music_control"
            }

        result = self.media_controller.handle_action(
            music_action,
            song_query
        )

        return {
            "success": result["success"],
            "reply": result["message"],
            "intent": "music_control"
        }

    # ---------------------------------
    # MAIN MESSAGE PROCESSING
    # ---------------------------------

    def send_message(self, message):

        message = str(message).strip()

        if not message:

            return {
                "success": False,
                "reply": "Please type something first."
            }

        modules = (
            self.engine,
            self.automation,
            self.website_automation,
            self.file_manager,
            self.system_info,
            self.media_controller,
            self.voice
        )

        if any(module is None for module in modules):

            return {
                "success": False,
                "reply": "EchoMind is not initialized properly."
            }

        try:

            if self.pending_action:

                confirmation_result = (
                    self._handle_pending_confirmation(message)
                )

                if confirmation_result is not None:
                    return confirmation_result

            result = self.engine.process_message(message)

            intent = result.get("intent", "unclear")

            entities = result.get("entities", {})

            confidence = float(
                result.get("confidence", 0)
            )

            print("Detected intent:", intent)
            print("Extracted entities:", entities)
            print("Confidence:", confidence)

            if confidence < 0.35:

                return {
                    "success": True,
                    "reply": (
                        "I'm not completely sure what you mean. "
                        "Could you explain that in another way?"
                    ),
                    "intent": "unclear"
                }

            path = str(
                entities.get("path") or ""
            ).strip()

            item_name = str(
                entities.get("item_name") or ""
            ).strip()

            destination = str(
                entities.get("destination") or ""
            ).strip()

            # OPEN APPLICATION
            if intent == "open_app":

                app_name = str(
                    entities.get("app_name") or ""
                ).strip()

                if not app_name:
                    return {
                        "success": True,
                        "reply": "Which application should I open?"
                    }

                action = self.automation.open_application(app_name)

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # CLOSE APPLICATION
            if intent == "close_app":

                app_name = str(
                    entities.get("app_name") or ""
                ).strip()

                if not app_name:
                    return {
                        "success": True,
                        "reply": "Which application should I close?"
                    }

                action = self.automation.close_application(app_name)

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # OPEN WEBSITE
            if intent == "open_website":

                website = str(
                    entities.get("website") or ""
                ).strip()

                if not website:
                    return {
                        "success": True,
                        "reply": "Which website should I open?"
                    }

                action = self.website_automation.open_website(website)

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # CREATE FOLDER
            
            if intent == "create_folder":

                folder_name = str(item_name or "").strip()
                parent_path = str(path or "").strip()

                # If Gemini puts the folder name in path instead of item_name.
                if not folder_name and parent_path:
                    folder_name = Path(parent_path).name
                    parent_path = ""

                if not folder_name:
                    return {
                        "success": True,
                        "reply": "What should I name the new folder?"
                    }

                action = self.file_manager.create_folder(
                    folder_name,
                    parent_path
                )

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent,
                    "path": action.get("path", "")
                }


            # CREATE FILE
            if intent == "create_file":

                file_name = item_name or path

                if not file_name:
                    return {
                        "success": True,
                        "reply": "What should I name the new file?"
                    }

                parent_path = path if item_name else ""

                action = self.file_manager.create_file(
                    file_name,
                    parent_path
                )

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # DELETE FILE OR FOLDER
            if intent in {"delete_file", "delete_folder"}:

                target_path = path or item_name

                if not target_path:
                    return {
                        "success": True,
                        "reply": "Which file or folder should I delete?"
                    }

                return self._ask_delete_confirmation(target_path)

            # RENAME FILE OR FOLDER
            if intent in {"rename_file", "rename_folder"}:

                if not path or not item_name:

                    return {
                        "success": True,
                        "reply": (
                            "Please tell me the current path "
                            "and the new name."
                        )
                    }

                action = self.file_manager.rename_item(
                    path,
                    item_name
                )

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # MOVE FILE OR FOLDER
            if intent in {"move_file", "move_folder"}:

                if not path or not destination:

                    return {
                        "success": True,
                        "reply": (
                            "Please tell me what to move "
                            "and the destination folder."
                        )
                    }

                action = self.file_manager.move_item(
                    path,
                    destination
                )

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # COPY FILE OR FOLDER
            if intent in {"copy_file", "copy_folder"}:

                if not path or not destination:

                    return {
                        "success": True,
                        "reply": (
                            "Please tell me what to copy "
                            "and the destination folder."
                        )
                    }

                action = self.file_manager.copy_item(
                    path,
                    destination
                )

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # SEARCH FILES
            if intent == "search_file":

                search_term = item_name or path

                if not search_term:

                    return {
                        "success": True,
                        "reply": "What should I search for?"
                    }

                action = self.file_manager.search_items(search_term)

                if action["success"] and action.get("results"):

                    reply = (
                        action["message"]
                        + "\n"
                        + "\n".join(action["results"])
                    )

                else:

                    reply = action["message"]

                return {
                    "success": action["success"],
                    "reply": reply,
                    "intent": intent
                }

            # OPEN FILE
            if intent == "open_file":

                target_path = path or item_name

                if not target_path:

                    return {
                        "success": True,
                        "reply": "Which file or folder should I open?"
                    }

                action = self.file_manager.open_item(target_path)

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # DEVICE INFORMATION
            if intent == "device_info":

                info_type = str(
                    entities.get("info_type") or ""
                ).strip()

                action = self.system_info.get_info(info_type)

                return {
                    "success": action["success"],
                    "reply": action["message"],
                    "intent": intent
                }

            # MUSIC AND MEDIA CONTROL
            if intent == "music_control":

                return self._handle_music_control(entities)

            # GENERAL QUESTIONS
            return {
                "success": True,
                "reply": result.get("reply", ""),
                "intent": intent
            }

        except Exception as error:

            print("Message processing error:", repr(error))

            return {
                "success": False,
                "reply": (
                    "Sorry! Something went wrong "
                    "while processing your request."
                )
            }

    # ---------------------------------
    # VOICE INPUT
    # ---------------------------------

    def listen_to_user(self):

        if self.voice is None:

            return {
                "success": False,
                "text": "",
                "message": "Voice assistant is not initialized."
            }

        return self.voice.listen()

    # ---------------------------------
    # VOICE OUTPUT
    # ---------------------------------

    def speak_response(self, text):

        if self.voice is None:

            return {
                "success": False,
                "message": "Voice assistant is not initialized."
            }

        return self.voice.speak(text)

    def stop_speaking(self):

        if self.voice is None:

            return {
                "success": False,
                "message": "Voice assistant is not initialized."
            }

        return self.voice.stop_speaking()

    # ---------------------------------
    # RESET CHAT
    # ---------------------------------

    def reset_chat(self):

        if self.engine is not None:
            self.engine.reset_conversation()

        self.pending_action = None

        if self.voice is not None:
            self.voice.stop_speaking()

        return {
            "success": True,
            "message": "Conversation reset successfully."
        }

    # ---------------------------------
    # INSTALLED APPLICATIONS
    # ---------------------------------

    def get_installed_apps(self):

        if self.automation is None:

            return {
                "success": False,
                "apps": []
            }

        return {
            "success": True,
            "apps": self.automation.list_applications()
        }
