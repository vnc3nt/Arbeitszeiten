// Date selector functionality
let selectedDate = null;
const overviewCache = new Map();
let activeActionRequests = 0;
let actionErrorTimer = null;
let latestHomeMutationId = 0;
const numberAnimationTokens = new WeakMap();

function formatDecimalComma(value) {
    const number = Number(value);

    if (Number.isNaN(number)) {
        return '';
    }

    const sign = number < -1e-9 ? '-' : '';
    const absVal = Math.abs(number);
    const totalMinutes = Math.round(absVal * 60);
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;
    return `${sign}${hours}:${String(minutes).padStart(2, '0')}`;
}

function formatGermanDate(dateValue) {
    const date = new Date(`${dateValue}T00:00:00`);
    return date.toLocaleDateString('de-DE');
}

function parseLocaleNumber(value) {
    if (value === null || value === undefined || value === '') {
        return 0;
    }

    const cleanStr = String(value).replace('h', '').replace('+', '').trim();
    if (cleanStr.includes(':')) {
        const isNegative = cleanStr.startsWith('-');
        const unsignedStr = isNegative ? cleanStr.slice(1) : cleanStr;
        const [hoursText, minutesText] = unsignedStr.split(':');
        const hours = Number.parseInt(hoursText, 10) || 0;
        const minutes = Number.parseInt(minutesText, 10) || 0;
        const decimal = hours + (minutes / 60);
        return isNegative ? -decimal : decimal;
    }

    const normalized = cleanStr.replace(',', '.');
    const number = Number.parseFloat(normalized);
    return Number.isNaN(number) ? 0 : number;
}

// Easing function for smooth animation
function easeOutCubic(t) {
    return 1 - Math.pow(1 - t, 3);
}

// Animate number change with smooth counter animation
function animateNumberChange(element, startValue, endValue, duration = 400) {
    if (!element || startValue === endValue) {
        return;
    }

    const animationToken = (numberAnimationTokens.get(element) || 0) + 1;
    numberAnimationTokens.set(element, animationToken);

    const difference = endValue - startValue;
    const startTime = performance.now();

    function update(currentTime) {
        if (numberAnimationTokens.get(element) !== animationToken) {
            return;
        }

        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const easeProgress = easeOutCubic(progress);
        const currentValue = startValue + difference * easeProgress;

        // Format and display the current value in clock format
        const sign = currentValue > 0 && element.closest('#total-hours-card') ? '+' : '';
        element.textContent = `${sign}${formatDecimalComma(currentValue)}`;

        // Continue animation if not finished
        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            // Ensure final value is exact
            if (numberAnimationTokens.get(element) === animationToken) {
                const finalSign = endValue > 0 && element.closest('#total-hours-card') ? '+' : '';
                element.textContent = `${finalSign}${formatDecimalComma(endValue)}`;
            }
        }
    }

    requestAnimationFrame(update);
}

function getSelectedDateValue() {
    const datePicker = document.getElementById('date-picker');
    return datePicker ? datePicker.value : selectedDate;
}

function getLoadingOverlay() {
    return document.getElementById('action-loading-indicator');
}

function getErrorBanner() {
    return document.getElementById('action-error-banner');
}

function showActionLoading() {
    activeActionRequests += 1;

    const indicator = getLoadingOverlay();
    if (indicator) {
        indicator.style.display = 'block';
        indicator.setAttribute('aria-hidden', 'false');
    }
}

function hideActionLoading() {
    activeActionRequests = Math.max(0, activeActionRequests - 1);

    if (activeActionRequests > 0) {
        return;
    }

    const indicator = getLoadingOverlay();
    if (indicator) {
        indicator.style.display = 'none';
        indicator.setAttribute('aria-hidden', 'true');
    }
}

function showActionError(message) {
    const banner = getErrorBanner();
    if (!banner) {
        return;
    }

    if (actionErrorTimer) {
        window.clearTimeout(actionErrorTimer);
    }

    banner.textContent = message;
    banner.classList.add('is-visible');
    banner.style.display = 'block';

    actionErrorTimer = window.setTimeout(() => {
        banner.classList.remove('is-visible');
        banner.style.display = 'none';
    }, 4200);
}

function startHomeMutation() {
    overviewCache.clear();
    latestHomeMutationId += 1;
    return latestHomeMutationId;
}

function isLatestHomeMutation(mutationId) {
    return mutationId === latestHomeMutationId;
}

// Zeigt Monats- und Gesamtstunden an; auch während eine Aufgabe weiterläuft.
function setHomeCards(monthHours, totalHours) {
    [['month-card', 'data-current-hours', monthHours], ['total-hours-card', 'data-hours', totalHours]]
        .forEach(([id, attribute, value]) => {
            const card = document.getElementById(id);
            const previous = parseLocaleNumber(card.getAttribute(attribute));
            card.setAttribute(attribute, String(value));
            animateNumberChange(card.querySelector('.card-value'), previous, value, 400);
        });
    setDynamicCardBackground();
    setMonthProgress();
}

async function fetchHomeState({ method = 'GET', dateValue = null, formData = null, includeOverview = false } = {}) {
    const url = new URL(window.location.href);

    if (dateValue) {
        url.searchParams.set('date', dateValue);
    }

    if (includeOverview) {
        url.searchParams.set('include_overview', '1');
    }

    showActionLoading();

    try {
        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
        const requestOptions = {
            method,
            headers: {
                'Accept': 'application/json',
                'X-Requested-With': 'fetch',
                'X-CSRFToken': csrfToken || ''
            }
        };

        if (formData) {
            requestOptions.body = formData;
            // Auch abschicken, wenn die Seite gerade verlassen wird
            requestOptions.keepalive = true;
        }

        const response = await fetch(method === 'POST' ? window.location.pathname : url.toString(), requestOptions);

        if (response.status === 401) {
            // Sitzung abgelaufen
            window.location.href = '/login';
        }

        if (!response.ok) {
            const body = await response.json().catch(() => null);
            const error = new Error(`Request failed (${response.status})`);
            error.userMessage = body?.error;
            throw error;
        }

        return await response.json();
    } finally {
        hideActionLoading();
    }
}

function renderOverviewData(overviewData) {
    const body = document.querySelector('#overviewModal .overview-body');

    if (!body || !overviewData) {
        return;
    }

    body.innerHTML = '';

    const years = Object.keys(overviewData).sort((a, b) => Number(b) - Number(a));

    years.forEach((yearKey) => {
        const yearContainer = document.createElement('div');
        yearContainer.className = 'overview-year';

        const yearHeading = document.createElement('h4');
        yearHeading.textContent = yearKey;
        yearContainer.appendChild(yearHeading);

        const months = Object.keys(overviewData[yearKey]).sort((a, b) => Number(b) - Number(a));

        months.forEach((monthKey) => {
            const monthData = overviewData[yearKey][monthKey];
            const monthContainer = document.createElement('div');
            monthContainer.className = 'overview-month';

            const monthHeader = document.createElement('div');
            monthHeader.className = 'month-header';

            const monthName = document.createElement('span');
            monthName.className = 'month-name';
            monthName.textContent = monthData.name;
            monthHeader.appendChild(monthName);

            if (monthData.difference !== null && monthData.difference !== undefined) {
                const differenceValue = Number(monthData.difference);
                const differenceSpan = document.createElement('span');
                differenceSpan.className = differenceValue > 0 ? 'month-surplus' : differenceValue < 0 ? 'month-deficit' : 'month-neutral';
                differenceSpan.textContent = differenceValue > 0 ? `+${formatDecimalComma(differenceValue)}` : differenceValue < 0 ? `${formatDecimalComma(differenceValue)}` : '0:00';
                monthHeader.appendChild(differenceSpan);
            }

            monthContainer.appendChild(monthHeader);

            (monthData.entries || []).forEach((entry) => {
                const entryRow = document.createElement('div');
                entryRow.className = 'overview-entry';
                entryRow.setAttribute('role', 'button');
                entryRow.tabIndex = 0;
                const openDay = () => {
                    closeOverviewModal();
                    selectDate(entry.date);
                };
                entryRow.addEventListener('click', openDay);
                entryRow.addEventListener('keydown', (event) => {
                    if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault();
                        openDay();
                    }
                });

                const entryDate = document.createElement('span');
                entryDate.className = 'entry-date';
                entryDate.textContent = formatGermanDate(entry.date);

                const entryHours = document.createElement('span');
                entryHours.className = 'entry-hours';
                entryHours.textContent = `${formatDecimalComma(entry.hours)}`;

                entryRow.appendChild(entryDate);
                entryRow.appendChild(entryHours);
                monthContainer.appendChild(entryRow);
            });

            yearContainer.appendChild(monthContainer);
        });

        body.appendChild(yearContainer);
    });
}

function applyHomeState(state) {
    if (!state) {
        return;
    }

    const datePicker = document.getElementById('date-picker');
    if (datePicker && state.selected_date) {
        datePicker.value = state.selected_date;
        selectedDate = state.selected_date;
    }

    if (state.selected_date) {
        localStorage.setItem('selectedDate', state.selected_date);

        const currentUrl = new URL(window.location.href);
        // Ohne Datum in der Adresse öffnet die App immer den aktuellen Tag
        if (state.selected_date === state.today) {
            currentUrl.searchParams.delete('date');
        } else {
            currentUrl.searchParams.set('date', state.selected_date);
        }
        window.history.replaceState({}, '', currentUrl.toString());
    }

    document.querySelectorAll('input[name="selected_date"]').forEach((input) => {
        if (state.selected_date) {
            input.value = state.selected_date;
        }
    });

    const monthCard = document.getElementById('month-card');
    monthCard.setAttribute('data-max-hours', String(state.current_max_hours_numeric));
    monthCard.querySelector('.card-title').textContent = state.selected_month_name;

    const maxHoursInput = document.getElementById('maxHoursInput');
    if (maxHoursInput) {
        maxHoursInput.placeholder = state.suggested_max_hours_display || '';
    }

    if (state.data_changed) {
        // Die Übersicht enthält alle Monate, also sind alle zwischengespeicherten Stände veraltet
        overviewCache.clear();
    }

    if (state.overview_data) {
        renderOverviewData(state.overview_data);
        overviewCache.set(state.selected_date || getSelectedDateValue(), state.overview_data);
    }

    TaskUI.apply(state);
    formatDateInput(state.selected_date === state.today);
}

function selectDate(dateValue) {
    if (!dateValue) return;
    
    selectedDate = dateValue;
    
    // Store selected date and refresh the page state without a full reload
    updateSelectedDate(dateValue);
}

async function updateSelectedDate(dateValue) {
    localStorage.setItem('selectedDate', dateValue);
    const pending = TaskUI.flush();
    const mutationId = startHomeMutation();

    try {
        await pending;
        const state = await fetchHomeState({ dateValue });
        // Bei schnellem Wechsel darf eine ältere Antwort die neuere nicht überschreiben
        if (!isLatestHomeMutation(mutationId)) {
            return;
        }
        applyHomeState(state);
    } catch (error) {
        if (!isLatestHomeMutation(mutationId)) {
            return;
        }
        showActionError('Datum konnte nicht aktualisiert werden. Bitte erneut versuchen.');
        console.error('Could not update selected date without reload:', error);
        const currentUrl = new URL(window.location.href);
        currentUrl.searchParams.set('date', dateValue);
        window.location.href = currentUrl.toString();
    }
}

function formatDateInput(isToday) {
    const datePicker = document.getElementById('date-picker');
    if (!datePicker || !datePicker.value) return;
    
    if (isToday) {
        datePicker.classList.add('is-today');
        let displaySpan = document.getElementById('today-label');
        if (!displaySpan) {
            displaySpan = document.createElement('span');
            displaySpan.id = 'today-label';
            datePicker.parentElement.appendChild(displaySpan);
        }
        displaySpan.textContent = document.documentElement.lang === 'en' ? 'Today' : 'Heute';
    } else {
        datePicker.classList.remove('is-today');
        const existingLabel = document.getElementById('today-label');
        if (existingLabel) {
            existingLabel.remove();
        }
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    const datePicker = document.getElementById('date-picker');
    
    if (!datePicker) {
        return;
    }
    
    selectedDate = datePicker.value;

    // Add event listener for async home actions
    document.querySelectorAll('form[data-home-action]').forEach((form) => {
        form.addEventListener('submit', async function(event) {
            event.preventDefault();

            const mutationId = startHomeMutation();

            try {
                const state = await fetchHomeState({
                    method: 'POST',
                    formData: new FormData(form)
                });

                if (!isLatestHomeMutation(mutationId)) {
                    return;
                }

                applyHomeState(state);

                if (form.dataset.homeAction === 'set_max_hours') {
                    closeMaxHoursModal();
                }
            } catch (error) {
                showActionError('Änderung konnte nicht gespeichert werden. Bitte erneut versuchen.');
                if (!isLatestHomeMutation(mutationId)) {
                    return;
                }

                console.error('Home action failed without reload:', error);
            }
        });
    });

    datePicker.addEventListener('change', function() {
        selectDate(this.value);
    });
});

// MaxHours Modal functions
function openMaxHoursModal() {
    const modal = document.getElementById('maxHoursModal');
    const input = document.getElementById('maxHoursInput');
    
    if (modal && input) {
        modal.style.display = 'block';
        input.focus();
    }
}

function closeMaxHoursModal() {
    const modal = document.getElementById('maxHoursModal');
    if (modal) {
        modal.style.display = 'none';
    }
}

function openOverviewModal() {
    const modal = document.getElementById('overviewModal');
    if (modal) {
        modal.style.display = 'block';

        const currentDate = getSelectedDateValue();
        const cachedOverview = overviewCache.get(currentDate);

        if (cachedOverview) {
            renderOverviewData(cachedOverview);
            return;
        }

        const body = modal.querySelector('.overview-body');
        if (body) {
            body.innerHTML = `
                <div class="overview-skeletons" aria-hidden="true">
                    <span class="sr-only">Inhalte werden geladen</span>
                    ${Array.from({ length: 6 }).map(() => `
                        <div class="skeleton-row">
                            <div class="skeleton-thumb"></div>
                            <div class="skeleton-lines">
                                <div class="skeleton-line short"></div>
                                <div class="skeleton-line long"></div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            `;
            // mark modal as busy for accessibility
            modal.setAttribute('aria-busy', 'true');
        }

        TaskUI.flush()
            .then(() => fetchHomeState({ dateValue: currentDate, includeOverview: true }))
            .then((state) => {
                if (state.overview_data) {
                    overviewCache.set(currentDate, state.overview_data);
                    renderOverviewData(state.overview_data);
                    // loading finished
                    modal.removeAttribute('aria-busy');
                }
            })
            .catch((error) => {
                const body = modal.querySelector('.overview-body');
                if (body) {
                    body.innerHTML = '<div class="overview-loading-container"><div class="overview-loading-text">Übersicht konnte nicht geladen werden.</div></div>';
                }
                modal.removeAttribute('aria-busy');
                showActionError('Übersicht konnte nicht geladen werden. Bitte erneut versuchen.');
                console.error('Overview loading failed:', error);
            });
    }
}

function closeOverviewModal() {
    const modal = document.getElementById('overviewModal');
    if (modal) {
        modal.style.display = 'none';
    }
}

// Close modal when clicking or touching outside
function handleModalClose(event) {
    const maxHoursModal = document.getElementById('maxHoursModal');
    const overviewModal = document.getElementById('overviewModal');
    
    if (maxHoursModal && event.target === maxHoursModal) {
        closeMaxHoursModal();
    }
    
    if (overviewModal && event.target === overviewModal) {
        closeOverviewModal();
    }
}

// Add both click and touch event listeners for modal closing
window.addEventListener('click', handleModalClose);
window.addEventListener('touchend', handleModalClose);