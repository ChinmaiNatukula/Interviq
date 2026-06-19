export function initTheme() {
    const themeToggleBtn = document.getElementById("theme-toggle");
    if (!themeToggleBtn) return;
    
    // Check local storage or system preference
    const savedTheme = localStorage.getItem("theme");
    const systemPrefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    
    if (savedTheme === "light") {
        document.body.classList.add("light-mode");
        themeToggleBtn.innerHTML = "🌙"; // show moon in light mode to switch back
    } else if (savedTheme === "dark") {
        document.body.classList.remove("light-mode");
        themeToggleBtn.innerHTML = "☀️";
    } else if (!systemPrefersDark) {
        // Default to light if system prefers light and nothing saved
        document.body.classList.add("light-mode");
        themeToggleBtn.innerHTML = "🌙";
    } else {
        themeToggleBtn.innerHTML = "☀️";
    }
    
    // Toggle action listener
    themeToggleBtn.addEventListener("click", () => {
        document.body.classList.toggle("light-mode");
        const isLight = document.body.classList.contains("light-mode");
        
        if (isLight) {
            localStorage.setItem("theme", "light");
            themeToggleBtn.innerHTML = "🌙";
        } else {
            localStorage.setItem("theme", "dark");
            themeToggleBtn.innerHTML = "☀️";
        }
    });
}
