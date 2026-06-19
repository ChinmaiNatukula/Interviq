export function initCoding(challenges, onFinish) {
    const editor = document.getElementById("code-editor");
    const tabsContainer = document.getElementById("problem-selector-tabs");
    const problemTitle = document.getElementById("problem-title");
    const problemDesc = document.getElementById("problem-description");
    const difficultyTag = document.getElementById("editor-difficulty-tag");
    const runBtn = document.getElementById("run-code-btn");
    const submitBtn = document.getElementById("submit-code-btn");
    const consoleOutput = document.getElementById("console-output");
    const runStatus = document.getElementById("run-status");

    let currentProblemIndex = 0;
    const codeSubmissions = {}; // key: problem_id, val: code_content

    // Initialize code submissions with problem stubs
    challenges.forEach(p => {
        codeSubmissions[p.id] = p.initial_code || "def solution():\n    pass\n";
    });

    // Custom editor hooks for Tab & Python Colon Auto-Indent
    editor.addEventListener("keydown", (e) => {
        if (e.key === "Tab") {
            e.preventDefault();
            const start = editor.selectionStart;
            const end = editor.selectionEnd;
            editor.value = editor.value.substring(0, start) + "    " + editor.value.substring(end);
            editor.selectionStart = editor.selectionEnd = start + 4;
            // Update stored code
            codeSubmissions[challenges[currentProblemIndex].id] = editor.value;
        }
        
        if (e.key === "Enter") {
            const start = editor.selectionStart;
            const value = editor.value;
            
            // Find start of current line
            const lastNewLine = value.lastIndexOf("\n", start - 1);
            const currentLine = value.substring(lastNewLine + 1, start);
            
            // Extract leading whitespace
            const leadingWhitespaceMatch = currentLine.match(/^\s*/);
            let indent = leadingWhitespaceMatch ? leadingWhitespaceMatch[0] : "";
            
            // Check for python colon detection
            if (currentLine.trim().endsWith(":")) {
                indent += "    "; // increment block
            }
            
            if (indent) {
                e.preventDefault();
                const insertion = "\n" + indent;
                editor.value = value.substring(0, start) + insertion + value.substring(start);
                editor.selectionStart = editor.selectionEnd = start + insertion.length;
                // Update stored code
                codeSubmissions[challenges[currentProblemIndex].id] = editor.value;
            }
        }
    });

    editor.addEventListener("input", () => {
        codeSubmissions[challenges[currentProblemIndex].id] = editor.value;
    });

    function selectProblem(index) {
        currentProblemIndex = index;
        const problem = challenges[index];
        
        // Update styling of tabs
        document.querySelectorAll(".editor-tab").forEach((tab, idx) => {
            if (idx === index) {
                tab.classList.add("active");
            } else {
                tab.classList.remove("active");
            }
        });

        // Set content
        problemTitle.textContent = problem.title;
        problemDesc.innerHTML = formatMarkdown(problem.description);
        difficultyTag.textContent = problem.difficulty || "Medium";
        editor.value = codeSubmissions[problem.id];
        
        // Reset console UI
        consoleOutput.textContent = "Run tests to verify solution correctness.";
        runStatus.textContent = "Ready";
    }

    function renderTabs() {
        tabsContainer.innerHTML = "";
        challenges.forEach((p, idx) => {
            const btn = document.createElement("button");
            btn.className = "editor-tab";
            if (idx === currentProblemIndex) btn.classList.add("active");
            btn.textContent = `Challenge ${idx + 1}`;
            btn.addEventListener("click", () => selectProblem(idx));
            tabsContainer.appendChild(btn);
        });
    }

    // Run test cases against current file
    runBtn.onclick = async () => {
        const problem = challenges[currentProblemIndex];
        const code = codeSubmissions[problem.id];
        const sessionId = sessionStorage.getItem("interviq_session_id");

        runStatus.textContent = "Running...";
        consoleOutput.textContent = "Executing code in remote sandbox container...";

        try {
            const response = await fetch("/api/code/run", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    session_id: sessionId,
                    problem_id: problem.id,
                    code: code
                })
            });

            if (!response.ok) throw new Error("Sandbox service failure");
            
            const results = await response.json();
            
            if (results.error) {
                runStatus.textContent = "Compilation Error";
                consoleOutput.innerHTML = `<span style="color: var(--danger);">${results.error}</span>`;
                return;
            }

            runStatus.textContent = results.passed ? "All Tests Passed" : "Tests Failed";
            
            let outputHTML = "";
            results.test_results.forEach(res => {
                const badge = res.passed ? '<span class="test-badge pass">PASS</span>' : '<span class="test-badge fail">FAIL</span>';
                outputHTML += `${badge} <strong>Case ${res.case}:</strong>\n`;
                outputHTML += `  Input:    ${res.input}\n`;
                outputHTML += `  Expected: ${res.expected}\n`;
                outputHTML += `  Got:      ${res.got !== null ? res.got : "Error: " + res.error}\n\n`;
            });
            consoleOutput.innerHTML = outputHTML;

        } catch (err) {
            runStatus.textContent = "Execution Error";
            consoleOutput.textContent = "Network Error: " + err.message;
        }
    };

    // Submit sandbox stage codes
    submitBtn.onclick = async () => {
        const sessionId = sessionStorage.getItem("interviq_session_id");
        const loadingOverlay = document.getElementById("loading-overlay");
        const loadingMsg = document.getElementById("loading-msg");

        loadingMsg.textContent = "Grading sandbox execution outcomes & loading Verbal Interview Stage...";
        loadingOverlay.style.display = "flex";

        try {
            const response = await fetch("/api/code/submit", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    session_id: sessionId,
                    submissions: codeSubmissions
                })
            });

            if (!response.ok) throw new Error("Sandbox submission failed");
            
            onFinish();
        } catch (err) {
            alert("Error submitting sandbox solutions: " + err.message);
            loadingOverlay.style.display = "none";
        }
    };

    // Helper parser for basic markdown description formatting
    function formatMarkdown(text) {
        if (!text) return "";
        return text
            .replace(/\n\n/g, "<br/><br/>")
            .replace(/\n/g, "<br/>")
            .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
            .replace(/`(.*?)`/g, "<code style='background:rgba(255,255,255,0.08); padding: 2px 4px; border-radius:4px; font-family:monospace;'>$1</code>");
    }

    // Set first problem view
    renderTabs();
    selectProblem(0);
}
