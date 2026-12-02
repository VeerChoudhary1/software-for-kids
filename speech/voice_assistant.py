
import speech_recognition as sr
import pyttsx3
import threading


class VoiceAssistant:

    def __init__(self):

        self.recognizer = sr.Recognizer()

        self.microphone_lock = threading.Lock()
        self.speech_lock = threading.Lock()

        self.is_speaking = False

        self.engine = pyttsx3.init()

        self.engine.setProperty("rate", 175)
        self.engine.setProperty("volume", 1.0)

        self.engine_lock = threading.Lock()

    def listen(self):

        if not self.microphone_lock.acquire(blocking=False):
            return {
                "success": False,
                "text": "",
                "message": "Microphone is already in use."
            }

        try:

            with sr.Microphone() as source:

                print("Listening...")

                self.recognizer.adjust_for_ambient_noise(
                    source,
                    duration=0.6
                )

                audio = self.recognizer.listen(
                    source,
                    timeout=5,
                    phrase_time_limit=12
                )

            print("Recognizing speech...")

            text = self.recognizer.recognize_google(
                audio,
                language="en-IN"
            )

            print("Recognized:", text)

            return {
                "success": True,
                "text": text,
                "message": "Speech recognized successfully."
            }

        except sr.WaitTimeoutError:

            return {
                "success": False,
                "text": "",
                "message": "I couldn't hear anything. Please try again."
            }

        except sr.UnknownValueError:

            return {
                "success": False,
                "text": "",
                "message": "I couldn't understand your speech. Please try again."
            }

        except sr.RequestError as error:

            print("Speech recognition service error:", repr(error))

            return {
                "success": False,
                "text": "",
                "message": "Speech recognition service is unavailable. Please check your internet connection."
            }

        except OSError as error:

            print("Microphone error:", repr(error))

            return {
                "success": False,
                "text": "",
                "message": "Microphone is unavailable. Please check microphone permissions and connection."
            }

        except Exception as error:

            print("Voice input error:", repr(error))

            return {
                "success": False,
                "text": "",
                "message": "Something went wrong while listening."
            }

        finally:

            self.microphone_lock.release()

    def speak(self, text):

        text = str(text).strip()

        if not text:
            return {
                "success": False,
                "message": "There is nothing to speak."
            }

        if not self.engine_lock.acquire(blocking=False):
            return {
                "success": False,
                "message": "Voice output is currently busy."
            }

        try:

            self.is_speaking = True

            self.engine.say(text)
            self.engine.runAndWait()

            return {
                "success": True,
                "message": "Speech completed."
            }

        except Exception as error:

            print("Text-to-speech error:", repr(error))

            return {
                "success": False,
                "message": "I could not speak the response."
            }

        finally:

            self.is_speaking = False
            self.engine_lock.release()

    def stop_speaking(self):

        try:

            self.engine.stop()

            self.is_speaking = False

            return {
                "success": True,
                "message": "Speech stopped."
            }

        except Exception as error:

            print("Speech stop error:", repr(error))

            return {
                "success": False,
                "message": "Could not stop speech."
            }
