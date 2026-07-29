document.addEventListener("DOMContentLoaded", () => {
    if (window.lucide) {
        lucide.createIcons();
    }
});

function switchTab(tab) {
    const loginForm = document.getElementById('modalLoginForm');
    const registerForm = document.getElementById('modalRegisterForm');
    const forgotForm = document.getElementById('modalForgotForm');
    
    const tabLogin = document.getElementById('modalTabLogin');
    const tabRegister = document.getElementById('modalTabRegister');
    const tabHeaders = document.getElementById('modalTabHeaders');

    loginForm.classList.add('hidden');
    registerForm.classList.add('hidden');
    forgotForm.classList.add('hidden');

    tabLogin.className = "flex-1 pb-3 text-sm font-semibold text-slate-400 border-b-2 border-transparent hover:text-slate-200 transition-all";
    tabRegister.className = "flex-1 pb-3 text-sm font-semibold text-slate-400 border-b-2 border-transparent hover:text-slate-200 transition-all";
    tabHeaders.classList.remove('hidden');

    if (tab === 'login') {
        loginForm.classList.remove('hidden');
        tabLogin.className = "flex-1 pb-3 text-sm font-semibold text-cyan-400 border-b-2 border-cyan-400 transition-all";
    } else if (tab === 'register') {
        registerForm.classList.remove('hidden');
        tabRegister.className = "flex-1 pb-3 text-sm font-semibold text-cyan-400 border-b-2 border-cyan-400 transition-all";
    } else if (tab === 'forgot') {
        forgotForm.classList.remove('hidden');
        tabHeaders.classList.add('hidden');
    }
}

function togglePassword(inputId, iconId) {
    const input = document.getElementById(inputId);
    const icon = document.getElementById(iconId);

    if (input.type === "password") {
        input.type = "text";
        icon.setAttribute("data-lucide", "eye-off");
    } else {
        input.type = "password";
        icon.setAttribute("data-lucide", "eye");
    }
    
    if (window.lucide) {
        lucide.createIcons();
    }
}
