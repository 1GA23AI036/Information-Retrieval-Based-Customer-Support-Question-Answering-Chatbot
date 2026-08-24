/* ============================================================
   ELEMENTS
============================================================ */

const heroSection = document.getElementById("heroSection");
const chatSection = document.getElementById("chatSection");

const questionInput = document.getElementById("questionInput");
const searchButton = document.getElementById("searchButton");

const chatInput = document.getElementById("chatInput");
const sendButton = document.getElementById("sendButton");

const chatMessages = document.getElementById("chatMessages");

const clearChatButton = document.getElementById("clearChat");

const loadingOverlay = document.getElementById("loadingOverlay");

const suggestions = document.querySelectorAll(".suggestion");


/* ============================================================
   CHAT STATE
============================================================ */

let chatHistory = [];


/* ============================================================
   START CHAT
============================================================ */

function startChat(question) {

    if (!question.trim()) {
        return;
    }

    heroSection.classList.add("hidden");

    chatSection.classList.remove("hidden");

    addUserMessage(question);

    askBackend(question);
}


/* ============================================================
   USER MESSAGE
============================================================ */

function addUserMessage(question) {

    const message = document.createElement("div");

    message.className = "message user-message";

    message.innerHTML = `
        <div class="message-content">

            <div class="user-label">
                You
            </div>

            <div class="user-bubble">
                ${escapeHTML(question)}
            </div>

        </div>
    `;

    chatMessages.appendChild(message);

    scrollToBottom();

    chatHistory.push({
        type: "user",
        text: question
    });
}


/* ============================================================
   BOT MESSAGE
============================================================ */

function addBotMessage(answer, score) {

    const message = document.createElement("div");

    message.className = "message bot-message";

    let scoreText = "";

    if (score !== undefined && score !== null) {

        let percentage = score;

        if (typeof score === "number" && score <= 1) {
            percentage = score * 100;
        }

        percentage = Math.round(percentage);

        scoreText = `
            <div class="match-score">
                IR match: ${percentage}%
            </div>
        `;
    }

    message.innerHTML = `
        <div class="message-content">

            <div class="bot-label">
                IR-QA Assistant
            </div>

            <div class="bot-row">

                <div class="bot-mini-avatar">
                    ✦
                </div>

                <div class="bot-bubble">
                    ${formatAnswer(answer)}
                </div>

            </div>

            ${scoreText}

        </div>
    `;

    chatMessages.appendChild(message);

    scrollToBottom();

    chatHistory.push({
        type: "assistant",
        text: answer,
        score: score
    });
}


/* ============================================================
   BACKEND REQUEST
============================================================ */

async function askBackend(question) {

    showLoading();

    try {

        /*
         * IMPORTANT:
         *
         * This calls your EXISTING Flask backend.
         * Backend logic is not changed.
         */

        const response = await fetch("/ask", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                question: question
            })

        });


        if (!response.ok) {

            throw new Error(
                `Server returned ${response.status}`
            );

        }


        const data = await response.json();


        /*
         * Supports common backend response names.
         */

        const answer =
            data.answer ||
            data.response ||
            data.result ||
            data.message ||
            "No answer was returned by the retrieval system.";


        const score =
            data.score ??
            data.similarity ??
            data.confidence ??
            null;


        addBotMessage(answer, score);

    }

    catch (error) {

        console.error("Backend error:", error);

        addBotMessage(
            "Sorry, I could not connect to the knowledge base. Please make sure the Flask backend is running.",
            null
        );

    }

    finally {

        hideLoading();

    }

}


/* ============================================================
   SEARCH BUTTON
============================================================ */

searchButton.addEventListener("click", function () {

    const question = questionInput.value.trim();

    startChat(question);

});


/* ============================================================
   ENTER KEY - LANDING PAGE
============================================================ */

questionInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter") {

        event.preventDefault();

        const question = questionInput.value.trim();

        startChat(question);

    }

});


/* ============================================================
   CHAT SEND BUTTON
============================================================ */

sendButton.addEventListener("click", function () {

    sendChatQuestion();

});


/* ============================================================
   CHAT ENTER KEY
============================================================ */

chatInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter") {

        event.preventDefault();

        sendChatQuestion();

    }

});


/* ============================================================
   SEND CHAT QUESTION
============================================================ */

function sendChatQuestion() {

    const question = chatInput.value.trim();

    if (!question) {
        return;
    }

    chatInput.value = "";

    askBackendWithHistory(question);

}


/* ============================================================
   ASK FROM CHAT
============================================================ */

async function askBackendWithHistory(question) {

    addUserMessage(question);

    showLoading();

    try {

        const response = await fetch("/ask", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                question: question
            })

        });


        if (!response.ok) {

            throw new Error(
                `Server returned ${response.status}`
            );

        }


        const data = await response.json();


        const answer =
            data.answer ||
            data.response ||
            data.result ||
            data.message ||
            "No answer found.";


        const score =
            data.score ??
            data.similarity ??
            data.confidence ??
            null;


        addBotMessage(answer, score);

    }

    catch (error) {

        console.error(error);

        addBotMessage(
            "Unable to connect to the retrieval backend.",
            null
        );

    }

    finally {

        hideLoading();

    }

}


/* ============================================================
   SUGGESTION BUTTONS
============================================================ */

suggestions.forEach(function (button) {

    button.addEventListener("click", function () {

        const question = button.textContent.trim();

        chatInput.value = question;

        sendChatQuestion();

    });

});


/* ============================================================
   CLEAR CHAT
============================================================ */

clearChatButton.addEventListener("click", function () {

    chatHistory = [];

    chatMessages.innerHTML = `
        <div class="welcome-message">

            <div class="welcome-icon">
                ✦
            </div>

            <h2>Start a new conversation</h2>

            <p>
                Ask a question and the retrieval engine
                will search the knowledge base.
            </p>

        </div>
    `;

});


/* ============================================================
   LOADING
============================================================ */

function showLoading() {

    loadingOverlay.classList.remove("hidden");

}


function hideLoading() {

    loadingOverlay.classList.add("hidden");

}


/* ============================================================
   SCROLL
============================================================ */

function scrollToBottom() {

    setTimeout(function () {

        chatMessages.scrollTop =
            chatMessages.scrollHeight;

    }, 50);

}


/* ============================================================
   ESCAPE HTML
============================================================ */

function escapeHTML(text) {

    const div = document.createElement("div");

    div.textContent = text;

    return div.innerHTML;

}


/* ============================================================
   FORMAT ANSWER
============================================================ */

function formatAnswer(text) {

    if (!text) {
        return "";
    }

    /*
     * Escape the answer first for safety.
     */

    let safeText = escapeHTML(String(text));


    /*
     * Preserve line breaks.
     */

    safeText = safeText.replace(/\n/g, "<br>");


    /*
     * Simple bold formatting.
     */

    safeText = safeText.replace(
        /\*\*(.*?)\*\*/g,
        "<strong>$1</strong>"
    );


    return safeText;

}


/* ============================================================
   INITIAL WELCOME STATE
============================================================ */

function initializeChat() {

    chatMessages.innerHTML = `
        <div class="welcome-message">

            <div class="welcome-icon">
                ✦
            </div>

            <h2>Start a new conversation</h2>

            <p>
                Ask a question and the retrieval engine
                will search the knowledge base.
            </p>

        </div>
    `;

}


initializeChat();