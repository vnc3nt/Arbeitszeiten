// Löst die Einstellung Automatisch/Dunkel/Hell in genau eine Klasse auf <html> auf.
// Die Werte dazu stehen in static/css/design.css.
const systemPrefersLight = window.matchMedia('(prefers-color-scheme: light)');

function designToken(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(`--${name}`).trim();
}

function applyTheme(theme) {
    const root = document.documentElement;
    const light = theme === 'light' || (theme !== 'dark' && systemPrefersLight.matches);
    root.classList.toggle('light-mode', light);
    root.classList.toggle('dark-mode', !light);
    root.setAttribute('data-theme', theme);
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', designToken('page'));
    // Tab-Symbol, Homescreen-Symbol und Manifest in der passenden Fassung
    document.querySelectorAll('link[data-themed]').forEach(link => {
        const href = link.getAttribute('href').replace(/(light|dark)(?=\.\w+(\?|$))/, light ? 'light' : 'dark');
        if (href !== link.getAttribute('href')) link.setAttribute('href', href);
    });
}

function storedTheme() {
    try {
        return localStorage.getItem('app-theme');
    } catch (error) {
        return null;
    }
}

applyTheme(storedTheme() || document.documentElement.getAttribute('data-theme') || 'auto');
systemPrefersLight.addEventListener?.('change', () => {
    applyTheme(document.documentElement.getAttribute('data-theme'));
});
