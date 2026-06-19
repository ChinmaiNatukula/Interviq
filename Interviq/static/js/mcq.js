export function initMCQ(mcqs, onFinish) {
    const cardMount = document.getElementById("mcq-card-mount");
    const prevBtn = document.getElementById("mcq-prev-btn");
    const nextBtn = document.getElementById("mcq-next-btn");
    const countDisplay = document.getElementById("mcq-q-count");
    const progressFill = document.getElementById("mcq-progress");
    
    let currentIndex = 0;
    const answers = {}; // key: q_id, val: selected_option_index

    function render() {
        cardMount.innerHTML = "";
        
        // Update stats
        countDisplay.textContent = `Question ${currentIndex + 1} of ${mcqs.length}`;
        const percent = ((currentIndex + 1) / mcqs.length) * 100;
        progressFill.style.width = `${percent}%`;

        // Render current question
        const q = mcqs[currentIndex];
        const qId = q.id;

        const card = document.createElement("div");
        card.className = "mcq-card active";
        
        const qText = document.createElement("h4");
        qText.style.fontSize = "18px";
        qText.style.lineHeight = "1.5";
        qText.textContent = q.question;
        card.appendChild(qText);

        const optionsContainer = document.createElement("div");
        optionsContainer.className = "mcq-options";

        q.options.forEach((optText, optIdx) => {
            const optDiv = document.createElement("div");
            optDiv.className = "mcq-option";
            if (answers[qId] === optIdx) {
                optDiv.classList.add("selected");
            }

            const radio = document.createElement("span");
            radio.className = "mcq-radio";
            optDiv.appendChild(radio);

            const textSpan = document.createElement("span");
            textSpan.textContent = optText;
            optDiv.appendChild(textSpan);

            optDiv.addEventListener("click", () => {
                // Select opt
                answers[qId] = optIdx;
                // Update styling
                document.querySelectorAll(".mcq-option").forEach(el => el.classList.remove("selected"));
                optDiv.classList.add("selected");
                
                // Enable next button if we have selection
                nextBtn.disabled = false;
            });

            optionsContainer.appendChild(optDiv);
        });

        card.appendChild(optionsContainer);
        cardMount.appendChild(card);

        // Update nav button state
        prevBtn.disabled = currentIndex === 0;
        
        if (currentIndex === mcqs.length - 1) {
            nextBtn.innerHTML = "<span>Submit Concepts Stage</span> <span>➔</span>";
        } else {
            nextBtn.innerHTML = "<span>Next Question</span>";
        }

        // Disable next button if current question is not answered
        nextBtn.disabled = answers[qId] === undefined;
    }

    prevBtn.onclick = () => {
        if (currentIndex > 0) {
            currentIndex--;
            render();
        }
    };

    nextBtn.onclick = async () => {
        const q = mcqs[currentIndex];
        if (answers[q.id] === undefined) return;

        if (currentIndex < mcqs.length - 1) {
            currentIndex++;
            render();
        } else {
            // Submit all MCQ responses to backend
            const sessionId = sessionStorage.getItem("interviq_session_id");
            const loadingOverlay = document.getElementById("loading-overlay");
            const loadingMsg = document.getElementById("loading-msg");

            loadingMsg.textContent = "Grading Concept Responses & Loading Code Sandbox...";
            loadingOverlay.style.display = "flex";

            try {
                const response = await fetch("/api/mcq/submit", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        session_id: sessionId,
                        answers: answers
                    })
                });

                if (!response.ok) throw new Error("MCQ submission failed");
                const data = await response.json();
                
                // Transition to next stage callback
                onFinish();
            } catch (err) {
                alert("Error submitting concepts: " + err.message);
                loadingOverlay.style.display = "none";
            }
        }
    };

    // Initial render
    render();
}
