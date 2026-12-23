function updateVignetteOverlay(color) {
    const overlay = document.getElementById('profile-vignette-overlay');
    if (!overlay) return;
    if (!color) {
        overlay.style.removeProperty('--profile-overlay-color');
    } else {
        overlay.style.setProperty('--profile-overlay-color', color);
    }
}

function selectProfile(select) {
    const selectedOption = select.options[select.selectedIndex];
    const profileColor = selectedOption?.getAttribute('data-color');
    if (profileColor) {
        updateVignetteOverlay(profileColor);
    } else {
        updateVignetteOverlay(null);
    }

    select.form.submit();
}

document.addEventListener('DOMContentLoaded', () => {
    const select = document.getElementById('profile-selector');
    if (select) {
        const selectedOption = select.options[select.selectedIndex];
        const profileColor = selectedOption?.getAttribute('data-color');
        if (profileColor) {
            updateVignetteOverlay(profileColor);
        }
    }
});

