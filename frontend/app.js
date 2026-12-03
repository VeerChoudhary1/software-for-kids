
// ==========================================
// ECHOMIND - CHAT AND VOICE EXPERIENCE
// Phase 10 - Step 3
// ==========================================

const input = document.getElementById("userInput");
const sendButton = document.getElementById("sendButton");
const micButton = document.getElementById("micButton");
const messages = document.getElementById("messages");
const chatArea = document.getElementById("chatArea");

const connectionText = document.getElementById("connectionText");
const statusDot = document.getElementById("statusDot");
const welcomeSection = document.getElementById("welcomeSection");
const newChatButton = document.getElementById("newChatButton");

let backendReady = false;
let isListening = false;
let isProcessing = false;


// ==========================================
// BACKEND CONNECTION
// ==========================================

function updateButtonStates() {
    sendButton.disabled = !backendReady || isProcessing;

    micButton.disabled =
        !backendReady || isListening || isProcessing;

    input.disabled = !backendReady;
    newChatButton.disabled = isListening || isProcessing;
}

function setConnection(connected, message) {
    backendReady = connected;

    connectionText.textContent = message;

    statusDot.style.background = connected
        ? "#42d6a0"
        : "#eab34c";

    statusDot.style.boxShadow = connected
        ? "0 0 0 4px #42d6a018"
        : "0 0 0 4px #eab34c18";

    updateButtonStates();
}

async function connectBackend() {
    try {
        if (!window.pywebview || !window.pywebview.api) {
            setConnection(false, "Waiting for connection...");
            return;
        }

        const result = await window.pywebview.api.get_status();

        if (result && result.success) {
            setConnection(true, "EchoMind is online");
        } else {
            setConnection(false, "Connection unavailable");
        }

    } catch (error) {
        console.error("Backend connection error:", error);
        setConnection(false, "Connection error");
    }
}

window.addEventListener("pywebviewready", connectBackend);


// ==========================================
// TIME AND SCROLL
// ==========================================

function currentTime() {
    return new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit"
    });
}

function scrollToLatest() {
    requestAnimationFrame(() => {
        chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: "smooth"
        });
    });
}


// ==========================================
// ADD MESSAGE
// ==========================================

function addMessage(text, sender) {
    if (welcomeSection) {
        welcomeSection.classList.add("hidden");
    }

    const message = document.createElement("div");
    message.className = `message ${sender}`;

    const icon = document.createElement("div");
    icon.className = "message-icon";

    icon.textContent = sender === "user" ? "🧒" : "🤖";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";

    bubble.textContent = String(text ?? "");

    const time = document.createElement("span");
    time.className = "message-time";
    time.textContent = currentTime();

    if (sender === "user") {
        message.appendChild(time);
        message.appendChild(bubble);
        message.appendChild(icon);
    } else {
        message.appendChild(icon);
        message.appendChild(bubble);
        message.appendChild(time);
    }

    messages.appendChild(message);

    scrollToLatest();
}


// ==========================================
// TYPING INDICATOR
// ==========================================

function showTypingIndicator() {
    removeTypingIndicator();

    const message = document.createElement("div");
    message.className = "message assistant";
    message.id = "typingIndicator";

    const icon = document.createElement("div");
    icon.className = "message-icon";
    icon.textContent = "🤖";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble typing-indicator";

    // Static HTML only; no user input is inserted here.
    bubble.innerHTML = "<span></span><span></span><span></span>";

    message.appendChild(icon);
    message.appendChild(bubble);

    messages.appendChild(message);

    scrollToLatest();
}

function removeTypingIndicator() {
    const indicator = document.getElementById("typingIndicator");

    if (indicator) {
        indicator.remove();
    }
}


// ==========================================
// SEND MESSAGE
// ==========================================

async function sendMessage(text = null, fromVoice = false) {
    const message = String(
        text !== null ? text : input.value
    ).trim();

    if (!message || isProcessing) {
        return;
    }

    if (!backendReady) {
        addMessage(
            "I'm still connecting. Please try again in a moment.",
            "assistant"
        );
        return;
    }

    isProcessing = true;

    updateButtonStates();

    addMessage(message, "user");

    input.value = "";

    showTypingIndicator();

    try {
        const response =
            await window.pywebview.api.send_message(message);

        removeTypingIndicator();

        const reply = response && response.reply
            ? response.reply
            : "I couldn't generate a response. Please try again.";

        addMessage(reply, "assistant");

        // Speak the response when the request came from voice.
        if (fromVoice && response && response.success) {
            micButton.classList.add("speaking");

            Promise.resolve()
                .then(() => window.pywebview.api.speak_response(reply))
                .catch(voiceError => {
                console.error("Voice output error:", voiceError);
                })
                .finally(() => {
                    micButton.classList.remove("speaking");
                });
        }

    } catch (error) {
        console.error("Message processing error:", error);

        removeTypingIndicator();

        addMessage(
            "Sorry! Something went wrong while processing your request. Please try again.",
            "assistant"
        );

    } finally {
        isProcessing = false;

        updateButtonStates();

        input.focus();
    }
}


// ==========================================
// SEND BUTTON
// ==========================================

sendButton.addEventListener("click", () => {
    sendMessage();
});


// ==========================================
// ENTER KEY
// ==========================================

input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
});


// ==========================================
// SUGGESTION BUTTONS
// ==========================================

document.querySelectorAll(".suggestion").forEach(button => {
    button.addEventListener("click", () => {
        sendMessage(button.dataset.message);
    });
});


// ==========================================
// MICROPHONE / VOICE INPUT
// ==========================================

micButton.addEventListener("click", async () => {
    if (!backendReady || isListening || isProcessing) {
        return;
    }

    isListening = true;

    micButton.classList.add("listening");
    micButton.title = "Listening... Speak now";

    updateButtonStates();

    addMessage(
        "I'm listening. Please speak now.",
        "assistant"
    );

    try {
        const result =
            await window.pywebview.api.listen_to_user();

        if (result && result.success && result.text) {
            await sendMessage(result.text, true);

        } else {
            addMessage(
                result && result.message
                    ? result.message
                    : "I couldn't understand your speech. Please try again.",
                "assistant"
            );
        }

    } catch (error) {
        console.error("Microphone error:", error);

        addMessage(
            "Microphone error. Please check your microphone and try again.",
            "assistant"
        );

    } finally {
        isListening = false;

        micButton.classList.remove("listening");
        micButton.classList.remove("speaking");

        micButton.title = "Speak to EchoMind";

        updateButtonStates();
    }
});


// ==========================================
// NEW CONVERSATION
// ==========================================

newChatButton.addEventListener("click", async () => {
    if (isProcessing || isListening || !backendReady) {
        return;
    }

    try {
        const result =
            await window.pywebview.api.reset_chat();

        if (!result || !result.success) {
            addMessage(
                "I couldn't start a new conversation. Please try again.",
                "assistant"
            );
            return;
        }

        messages.replaceChildren();

        removeTypingIndicator();

        if (welcomeSection) {
            welcomeSection.classList.remove("hidden");
        }

        input.value = "";
        input.focus();

    } catch (error) {
        console.error("New conversation error:", error);

        addMessage(
            "I couldn't reset the conversation. Please try again.",
            "assistant"
        );
    }
});


// ==========================================
// INITIAL UI STATE
// ==========================================

micButton.title = "Speak to EchoMind";

setConnection(false, "Connecting to EchoMind...");

// Handle cases where the backend is already available
// before the event listener is registered.
if (window.pywebview && window.pywebview.api) {
    connectBackend();
}
