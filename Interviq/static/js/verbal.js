export function initVerbal(initialQuestion, onFinish) {
    const recordBtn = document.getElementById("toggle-record-btn");
    const submitBtn = document.getElementById("submit-verbal-btn");
    const sttPreview = document.getElementById("stt-preview");
    const recIndicator = document.getElementById("recording-indicator-label");
    const waveContainer = document.getElementById("voice-wave-container");
    const qTitle = document.getElementById("verbal-q-title");
    const qText = document.getElementById("verbal-question-text");
    const dialogueHistory = document.getElementById("dialogue-history");
    const avatarStatusLabel = document.getElementById("avatar-status-label");
    const avatarDot = document.getElementById("interviewer-status-dot");
    
    let currentQuestionIndex = 1; // 1 to 6
    let recognition = null;
    let isRecording = false;
    let currentQuestionText = initialQuestion;

    // Load initial question text
    qText.textContent = initialQuestion;
    qTitle.textContent = `Question 1 of 6`;

    // Append initial interviewer bubble
    appendDialogueBubble("interviewer", initialQuestion);
    speakUtterance(initialQuestion);

    // Initialize Web Speech STT Recognition
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = "en-US";

        recognition.onresult = (event) => {
            let transcript = "";
            for (let i = event.resultIndex; i < event.results.length; ++i) {
                transcript += event.results[i][0].transcript;
            }
            sttPreview.value = transcript;
            submitBtn.disabled = !transcript.trim();
        };

        recognition.onerror = (e) => {
            console.error("Speech Recognition Error: ", e.error);
        };

        recognition.onend = () => {
            if (isRecording) {
                // If stopped unexpectedly, restart
                try { recognition.start(); } catch(e) {}
            }
        };
    } else {
        sttPreview.placeholder = "Web Speech API is not supported on this browser. You can type your response manually into this text box instead.";
        sttPreview.readOnly = false; // Allow typing as fallback
        
        sttPreview.addEventListener("input", () => {
            submitBtn.disabled = !sttPreview.value.trim();
        });
    }

    // Toggle recording audio states
    recordBtn.onclick = () => {
        if (!recognition) {
            alert("Speech recognition is not supported in this browser. Please type your answer directly in the box.");
            return;
        }

        if (isRecording) {
            // Stop recording
            isRecording = false;
            recognition.stop();
            recordBtn.innerHTML = "🎙️ Record Response";
            recordBtn.style.background = ""; // Reset red
            recIndicator.style.display = "none";
            waveContainer.classList.remove("recording");
        } else {
            // Start recording
            isRecording = true;
            sttPreview.value = "";
            submitBtn.disabled = true;
            try {
                recognition.start();
                recordBtn.innerHTML = "⏹️ Stop Recording";
                recordBtn.style.background = "linear-gradient(135deg, #111 0%, #222 100%)";
                recIndicator.style.display = "inline-flex";
                waveContainer.classList.add("recording");
            } catch (err) {
                console.error("Failed to start Speech Recognition: ", err);
                isRecording = false;
            }
        }
    };

    // Voice Synthesis Text-to-Speech (TTS)
    function speakUtterance(text) {
        if (!("speechSynthesis" in window)) return;
        
        // Stop any active speech
        window.speechSynthesis.cancel();
        
        const utterance = new SpeechSynthesisUtterance(text);
        
        // Find a professional voice if possible
        const voices = window.speechSynthesis.getVoices();
        const preferredVoice = voices.find(v => v.name.includes("Google US English") || v.name.includes("Natural"));
        if (preferredVoice) utterance.voice = preferredVoice;

        utterance.onstart = () => {
            avatarStatusLabel.textContent = "Speaking...";
            avatarDot.className = "status-dot speaking";
        };

        utterance.onend = () => {
            avatarStatusLabel.textContent = "Listening...";
            avatarDot.className = "status-dot";
        };

        window.speechSynthesis.speak(utterance);
    }

    // Append bubble to history
    function appendDialogueBubble(sender, text) {
        const bubble = document.createElement("div");
        bubble.className = `dialogue-bubble ${sender}`;
        bubble.textContent = text;
        dialogueHistory.appendChild(bubble);
        dialogueHistory.scrollTop = dialogueHistory.scrollHeight;
    }

    submitBtn.onclick = async () => {
        // Stop recording if active
        if (isRecording) {
            recordBtn.click();
        }

        const answer = sttPreview.value.trim();
        if (!answer) return;

        const sessionId = sessionStorage.getItem("interviq_session_id");
        const loadingOverlay = document.getElementById("loading-overlay");
        const loadingMsg = document.getElementById("loading-msg");

        loadingMsg.textContent = "Adaptive Evaluator grading and planning next topic...";
        loadingOverlay.style.display = "flex";
        submitBtn.disabled = true;

        try {
            // Append candidate response immediately to history
            appendDialogueBubble("candidate", answer);

            const response = await fetch("/api/verbal/submit-answer", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    session_id: sessionId,
                    answer: answer
                })
            });

            if (!response.ok) throw new Error("Verbal submission failed");
            
            const data = await response.json();
            loadingOverlay.style.display = "none";

            if (data.finished) {
                // Compile scorecard reports
                loadingMsg.textContent = "Synthesis panel compiling evaluation scorecard...";
                loadingOverlay.style.display = "flex";

                const finishResponse = await fetch("/api/interview/finish", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ session_id: sessionId })
                });

                if (!finishResponse.ok) throw new Error("Synthesis report compile failed");
                
                // Navigate to scorecard
                window.location.href = `/scorecard?session_id=${sessionId}`;
            } else {
                // Progress to next question
                currentQuestionIndex = data.question_index + 1;
                currentQuestionText = data.next_question;

                qTitle.textContent = `Question ${currentQuestionIndex} of 6`;
                qText.textContent = data.next_question;

                // Speech and dialogue update
                const bridgeText = `${data.transition_tone} ${data.next_question}`;
                appendDialogueBubble("interviewer", bridgeText);
                speakUtterance(bridgeText);

                // Reset STT inputs
                sttPreview.value = "";
                submitBtn.disabled = true;
            }

        } catch (err) {
            alert("Error submit verbal response: " + err.message);
            loadingOverlay.style.display = "none";
            submitBtn.disabled = false;
        }
    };
}
