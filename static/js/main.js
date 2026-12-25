function togglePassword() {
    const pass = document.getElementById('auth_pass') || document.getElementById('password');
    if (!pass) return;
    pass.type = pass.type === 'password' ? 'text' : 'password';
}

window.addEventListener('DOMContentLoaded', () => {
    const errorBox = document.getElementById('error-msg');
    if (errorBox) {
        errorBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
});