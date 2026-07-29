// Mobile Drawer Toggle Function
function toggleMobileMenu() {
    const drawer = document.getElementById('mobileDrawer');
    const icon = document.getElementById('menuIcon');
    
    if (!drawer || !icon) return;

    const isHidden = drawer.classList.contains('hidden');
    
    if (isHidden) {
        drawer.classList.remove('hidden');
        icon.setAttribute('data-lucide', 'x');
    } else {
        drawer.classList.add('hidden');
        icon.setAttribute('data-lucide', 'menu');
    }
    
    // Re-initialize Lucide icon state
    if (window.lucide) {
        lucide.createIcons();
    }
}

// Global Modal Controls
function openAuthModal(defaultTab = 'login') {
    const modal = document.getElementById('authModal');
    if (modal) {
        modal.classList.remove('hidden');
        if (typeof switchTab === 'function') {
            switchTab(defaultTab);
        }
    }
}

function closeAuthModal() {
    const modal = document.getElementById('authModal');
    if (modal) {
        modal.classList.add('hidden');
    }
}

// Close modal when clicking outside box
window.onclick = function(event) {
    const modal = document.getElementById('authModal');
    if (event.target === modal) {
        closeAuthModal();
    }
};
