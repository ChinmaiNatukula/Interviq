import { initTheme } from "./theme.js";

document.addEventListener("DOMContentLoaded", () => {
    initTheme();

    const urlParams = new URLSearchParams(window.location.search);
    let sessionId = urlParams.get("session_id");
    const isPublic = urlParams.get("public") === "true";

    if (!sessionId) {
        // Fallback to local session storage if available
        sessionId = sessionStorage.getItem("interviq_session_id");
    }

    if (!sessionId) {
        alert("No interview session scorecard found. Redirecting to onboarding...");
        window.location.href = "/";
        return;
    }

    // DOM Elements
    const candidateDetails = document.getElementById("candidate-header-details");
    const overallRating = document.getElementById("overall-rating-label");
    const mcqScore = document.getElementById("mcq-final-score");
    const codingScore = document.getElementById("coding-final-score");
    const verbalScore = document.getElementById("verbal-final-score");
    const strengthsList = document.getElementById("strengths-list");
    const improvementsList = document.getElementById("improvements-list");
    const recommendationsBox = document.getElementById("recommendations-box");
    const roadmapBox = document.getElementById("roadmap-box");
    
    const downloadBtn = document.getElementById("download-pdf-btn");
    const shareBtn = document.getElementById("share-link-btn");
    const emailForm = document.getElementById("email-report-form");
    const recipientEmail = document.getElementById("recipient-email");
    const loadingOverlay = document.getElementById("loading-overlay");

    let candidateName = "Candidate";

    // 1. Fetch scorecard details
    async function loadScorecard() {
        try {
            const response = await fetch(`/api/report/${sessionId}?public=${isPublic}`);
            if (!response.ok) {
                throw new Error("Unable to fetch session scorecard details.");
            }

            const data = await response.json();
            const info = data.candidate_info;
            const card = data.scorecard;

            candidateName = info.name || "Candidate";

            // Render header
            candidateDetails.textContent = `${info.role} | ${info.seniority} Level | Skills: ${info.skills.join(", ")}`;
            overallRating.textContent = card.overall_rating;

            // Render scores
            mcqScore.textContent = `${card.mcq_score}/100`;
            codingScore.textContent = `${card.coding_score}/100`;
            verbalScore.textContent = `${card.verbal_score}/10`;

            // Render strengths list
            strengthsList.innerHTML = "";
            card.strengths.forEach(s => {
                const li = document.createElement("li");
                li.textContent = s;
                strengthsList.appendChild(li);
            });

            // Render improvements list
            improvementsList.innerHTML = "";
            card.improvements.forEach(i => {
                const li = document.createElement("li");
                li.textContent = i;
                improvementsList.appendChild(li);
            });

            // Recommendations
            recommendationsBox.textContent = card.recommendations || "No recommendations generated.";

            // Roadmap steps
            roadmapBox.innerHTML = "";
            if (card.roadmap && card.roadmap.length > 0) {
                card.roadmap.forEach((step, idx) => {
                    const stepDiv = document.createElement("div");
                    stepDiv.className = "glass-panel";
                    stepDiv.style.padding = "15px 20px";
                    stepDiv.style.background = "rgba(255,255,255,0.02)";
                    stepDiv.style.borderRadius = "10px";
                    
                    const stepTitle = document.createElement("h5");
                    stepTitle.style.color = "var(--accent-color)";
                    stepTitle.style.marginBottom = "5px";
                    stepTitle.textContent = `Phase ${idx + 1}`;

                    const stepText = document.createElement("p");
                    stepText.style.fontSize = "14px";
                    stepText.style.color = "var(--text-secondary)";
                    stepText.textContent = step;

                    stepDiv.appendChild(stepTitle);
                    stepDiv.appendChild(stepText);
                    roadmapBox.appendChild(stepDiv);
                });
            } else {
                roadmapBox.textContent = "Roadmap not generated.";
            }

        } catch (err) {
            alert("Error loading scorecard: " + err.message);
        }
    }

    // 2. Export PDF action
    downloadBtn.onclick = () => {
        loadingOverlay.style.display = "flex";
        
        // Target content
        const element = document.getElementById("scorecard-print-area");
        
        // Hide UI elements in print
        const style = document.createElement('style');
        style.innerHTML = `
            .no-print { display: none !important; }
            body { background: #ffffff !important; color: #000000 !important; }
            .glass-panel { background: #ffffff !important; border: 1px solid #ddd !important; color: #333 !important; box-shadow: none !important; }
            .text-glow { color: #8a2be2 !important; -webkit-text-fill-color: initial !important; background: none !important; }
            .scorecard-stat { background: #f8f9fa !important; border: 1px solid #ddd !important; }
            .scorecard-stat-val { color: #8a2be2 !important; }
            p, span, li { color: #333333 !important; }
        `;
        document.head.appendChild(style);

        const filename = `Interviq_Scorecard_${candidateName.replace(/\s+/g, "_")}.pdf`;

        const opt = {
            margin:       10,
            filename:     filename,
            image:        { type: "jpeg", quality: 0.98 },
            html2canvas:  { scale: 2, useCORS: true, backgroundColor: "#ffffff" },
            jsPDF:        { unit: "mm", format: "a4", orientation: "portrait" }
        };

        // Run download
        html2pdf().set(opt).from(element).save().then(() => {
            document.head.removeChild(style);
            loadingOverlay.style.display = "none";
        }).catch(err => {
            console.error("PDF export failure: ", err);
            document.head.removeChild(style);
            loadingOverlay.style.display = "none";
            alert("PDF generation failed: " + err.message);
        });
    };

    // 3. Share URL link copier
    shareBtn.onclick = () => {
        const shareUrl = `${window.location.origin}/scorecard?session_id=${sessionId}&public=true`;
        navigator.clipboard.writeText(shareUrl).then(() => {
            alert("Copied public scorecard link to clipboard!");
        }).catch(err => {
            console.error("Clipboard copy failed: ", err);
            alert(`Share link: ${shareUrl}`);
        });
    };

    // 4. Send email scorecard copy
    emailForm.onsubmit = async (e) => {
        e.preventDefault();
        const email = recipientEmail.value.trim();
        if (!email) return;

        const emailBtn = emailForm.querySelector("button[type='submit']");
        emailBtn.disabled = true;
        emailBtn.textContent = "Queuing...";

        try {
            const response = await fetch(`/api/report/${sessionId}/email`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email: email })
            });

            if (!response.ok) throw new Error("Email sending failed");
            
            alert(`Scorecard email successfully queued for ${email}!`);
            recipientEmail.value = "";
        } catch (err) {
            alert("Error sending email scorecard: " + err.message);
        } finally {
            emailBtn.disabled = false;
            emailBtn.textContent = "Send Email";
        }
    };

    // Load content
    loadScorecard();
});
