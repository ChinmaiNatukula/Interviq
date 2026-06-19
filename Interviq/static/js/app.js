import { initTheme } from "./theme.js";
import { initMCQ } from "./mcq.js";
import { initCoding } from "./coding.js";
import { initVerbal } from "./verbal.js";

document.addEventListener("DOMContentLoaded", () => {
    // 1. Initialise the styling theme switcher
    initTheme();

    const sessionId = sessionStorage.getItem("interviq_session_id");
    if (!sessionId) {
        // No session exists, redirect back to onboarding setup
        window.location.href = "/";
        return;
    }

    // Load curriculum data from session storage
    const mcqs = JSON.parse(sessionStorage.getItem("interviq_mcqs") || "[]");
    const challenges = JSON.parse(sessionStorage.getItem("interviq_challenges") || "[]");
    const initialVerbal = sessionStorage.getItem("interviq_initial_verbal") || "";

    // Panels
    const mcqPanel = document.getElementById("mcq-stage");
    const codingPanel = document.getElementById("coding-stage");
    const verbalPanel = document.getElementById("verbal-stage");

    // Stage steps indicators
    const step1 = document.getElementById("step-1");
    const step2 = document.getElementById("step-2");
    const step3 = document.getElementById("step-3");

    // Transition functions
    function showMCQ() {
        mcqPanel.style.display = "block";
        codingPanel.style.display = "none";
        verbalPanel.style.display = "none";
        
        step1.classList.add("active");
        step2.classList.remove("active");
        step3.classList.remove("active");
        
        initMCQ(mcqs, () => {
            // Callback when MCQ phase finishes
            showCoding();
        });
    }

    function showCoding() {
        mcqPanel.style.display = "none";
        codingPanel.style.display = "block";
        verbalPanel.style.display = "none";
        
        step1.classList.remove("active");
        step2.classList.add("active");
        step3.classList.remove("active");
        
        // Hide loader overlay
        document.getElementById("loading-overlay").style.display = "none";

        initCoding(challenges, () => {
            // Callback when Coding phase finishes
            showVerbal();
        });
    }

    function showVerbal() {
        mcqPanel.style.display = "none";
        codingPanel.style.display = "none";
        verbalPanel.style.display = "block";
        
        step1.classList.remove("active");
        step2.classList.remove("active");
        step3.classList.add("active");

        // Hide loader overlay
        document.getElementById("loading-overlay").style.display = "none";

        initVerbal(initialVerbal, () => {
            // Finished verbal interview
            // Scorecard redirect is handled inside verbal module submission
        });
    }

    // Start with Stage 1 (Concepts MCQ)
    showMCQ();
});
