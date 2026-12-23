// Aufgabenblöcke der Startseite. Zeiten sind Minuten seit Mitternacht (Serverzeit).
// Der Server liefert den Stand; laufende Zeit wird hier nur für die Anzeige weitergezählt.
const TaskUI = (() => {
    const DAY = 24 * 60;
    const GAP_HIT = 16; // zusätzliche Tippfläche links und rechts des schmalen Zwischenraums
    const ICONS = {
        play: '<path d="M7 4v16l13-8z"/>',
        pause: '<path d="M8 5v14M16 5v14"/>',
        plus: '<path d="M12 5v14M5 12h14"/>',
        check: '<path d="M5 12l5 5L20 7"/>'
    };

    let texts = {};
    let el = {};
    let state = null;
    let fetchedAt = 0;
    let selectedId = null;
    let draft = null;
    let queue = Promise.resolve();
    let titleTimer = null;
    let lastMinute = null;
    let askedStaleId = null;
    let focusedEndMinute = null;

    const t = (key) => texts[`task.${key}`] || key;
    const pad = (n) => String(n).padStart(2, '0');
    const clock = (min) => `${pad(Math.floor(min / 60) % 24)}:${pad(min % 60)}`;
    const duration = (min) => `${Math.floor(min / 60)}:${pad(min % 60)}`;
    const clamp = (value, low, high) => Math.min(Math.max(value, low), high);

    function parseClock(value, midnightIsEnd = false) {
        if (!/^\d\d:\d\d/.test(value || '')) return null;
        const [hours, minutes] = value.split(':').map(Number);
        const total = hours * 60 + minutes;
        return midnightIsEnd && total === 0 ? DAY : total;
    }

    // --- Zeitrechnung ---

    function nowMinute() {
        return Math.floor((state.now_seconds + (Date.now() - fetchedAt) / 1000) / 60);
    }

    const isToday = () => state.selected_date === state.today;
    const isOpen = (task) => task.start !== null && task.end === null;

    function endOf(task) {
        if (!isOpen(task)) return task.end;
        if (!isToday()) return task.start + task.duration;
        const next = state.tasks.filter((o) => o !== task && o.start !== null && o.start >= task.start);
        return Math.max(task.start, Math.min(nowMinute(), DAY, ...next.map((o) => o.start)));
    }

    // Angezeigtes Ende: bei einer pausierten Aufgabe der Zeitpunkt der Pause
    function shownEndOf(task) {
        if (!task.paused || !isToday()) return endOf(task);
        return Math.min(endOf(task), Math.max(task.paused_at, task.start + task.duration));
    }

    function durationOf(task) {
        if (!task.running || !isToday()) return task.duration;
        const end = endOf(task);
        return Math.min(task.duration + Math.max(0, end - task.asOf), end - task.start);
    }

    function maxDuration(task) {
        if (task.start !== null) return endOf(task) - task.start;
        const others = state.tasks.filter((o) => o !== task).reduce((sum, o) => sum + durationOf(o), 0);
        return Math.max(task.duration, DAY - others);
    }

    const dayMinutes = () => state.tasks.reduce((sum, task) => sum + durationOf(task), 0);
    const selectedTask = () => (draft ? null : state.tasks.find((task) => task.id === selectedId) || null);
    const openTask = () => (isToday() ? state.tasks.find(isOpen) : null) || null;
    const timedTasks = () => state.tasks.filter((task) => task.start !== null);

    // --- Server ---

    function apply(serverState) {
        const dateChanged = !state || state.selected_date !== serverState.selected_date;
        state = JSON.parse(JSON.stringify(serverState));
        fetchedAt = Date.now();
        lastMinute = nowMinute();
        state.tasks.forEach((task) => { task.asOf = isOpen(task) && isToday() ? endOf(task) : 0; });
        state.baseMinutes = dayMinutes();

        if (dateChanged) {
            draft = null;
            selectedId = null;
        }
        if (!state.tasks.some((task) => task.id === selectedId)) {
            const fallback = openTask() || state.tasks[state.tasks.length - 1];
            selectedId = fallback ? fallback.id : null;
        }
        render();
        showStaleDialog();
    }

    // Buchungen laufen nacheinander, damit z. B. ein Titel vor "Nächste" gespeichert ist.
    function post(action, fields = {}, optimistic = null) {
        const formData = new FormData();
        formData.append('action', action);
        formData.append('selected_date', state.selected_date);
        Object.entries(fields).forEach(([key, value]) => formData.append(key, value));

        const mutationId = startHomeMutation();
        if (optimistic) {
            optimistic();
            render();
        }
        queue = queue.then(async () => {
            try {
                const response = await fetchHomeState({ method: 'POST', formData });
                if (['start', 'add_task'].includes(action)) {
                    draft = null;
                    selectedId = response.task_id;
                } else if (selectedId === 0) {
                    // Aus dem alten Eintrag ist ein gespeicherter Block geworden.
                    selectedId = response.task_id;
                }
                if (isLatestHomeMutation(mutationId)) applyHomeState(response);
                return true;
            } catch (error) {
                showActionError(error.userMessage || t('error.generic'));
                refresh();
                return false;
            }
        });
        return queue;
    }

    function refresh() {
        if (!state) return;
        const mutationId = startHomeMutation();
        const dateValue = isToday() ? null : state.selected_date;
        queue = queue.then(async () => {
            try {
                const response = await fetchHomeState({ dateValue });
                if (isLatestHomeMutation(mutationId)) applyHomeState(response);
            } catch (error) {
                console.error('Could not refresh tasks:', error);
            }
        });
    }

    // Speichert offene Eingaben und wartet auf alle laufenden Buchungen.
    function flush() {
        commitTitle();
        return queue;
    }

    // --- Eingaben ---

    function commitTitle() {
        window.clearTimeout(titleTimer);
        const task = state && selectedTask();
        if (!task) return;
        const title = el.title.value.trim();
        if (title === task.title) return;
        task.title = title;
        post('set_title', { task_id: task.id, title });
    }

    function commitTime(input, field) {
        const value = parseClock(input.value, field === 'end');
        if (draft) {
            setDraftTime(field, value);
            return;
        }
        const task = selectedTask();
        const ignored = value === null || !task || value === task[field]
            || (field === 'end' && task.paused && value === shownEndOf(task))
            // iOS trägt beim Öffnen eines leeren Feldes die aktuelle Zeit ein.
            || (field === 'end' && task.running && value === focusedEndMinute);
        if (ignored) {
            render();
            return;
        }
        post('set_times', { task_id: task.id, [field]: input.value.slice(0, 5) });
    }

    function setDraftTime(field, value) {
        draft[field] = value;
        draft.duration = Math.max(0, draftSpan() - draft.deducted);
        render();
    }

    const draftSpan = () => (draft.start === null || draft.end === null ? 0 : Math.max(0, draft.end - draft.start));

    function changeDuration(minutes, action, fields) {
        if (draft) {
            draft.duration = clamp(minutes, 0, draftSpan());
            draft.deducted = draftSpan() - draft.duration;
            render();
            return;
        }
        const task = selectedTask();
        if (!task) return;
        const next = clamp(minutes, 0, maxDuration(task));
        if (next === durationOf(task)) {
            render();
            return;
        }
        post(action, { task_id: task.id, ...fields }, () => {
            task.duration = next;
            task.asOf = isOpen(task) ? endOf(task) : 0;
        });
    }

    function step(delta) {
        commitTitle();
        const current = draft ? draft.duration : durationOf(selectedTask());
        changeDuration(current + delta, delta > 0 ? 'add_30' : 'sub_30', {});
    }

    function openDurationInput() {
        el.duration.hidden = true;
        el.durationInput.hidden = false;
        el.durationInput.value = clock(draft ? draft.duration : durationOf(selectedTask()));
        el.durationInput.focus();
        try { el.durationInput.showPicker(); } catch (e) { /* nicht überall verfügbar */ }
    }

    function closeDurationInput(save) {
        if (el.durationInput.hidden) return;
        const minutes = parseClock(el.durationInput.value);
        el.durationInput.hidden = true;
        el.duration.hidden = false;
        if (save && minutes !== null) changeDuration(minutes, 'set_duration', { duration: clock(minutes) });
    }

    function select(id) {
        commitTitle();
        draft = null;
        selectedId = id;
        render();
    }

    function startDraft(start, end) {
        commitTitle();
        draft = { start, end, title: '', duration: 0, deducted: 0 };
        draft.duration = draftSpan();
        render();
    }

    function draftAfterLast() {
        const timed = timedTasks();
        const last = timed[timed.length - 1];
        if (!last || endOf(last) >= DAY) startDraft(null, null);
        else startDraft(endOf(last), Math.min(endOf(last) + 60, isToday() ? nowMinute() : DAY));
    }

    async function saveDraft() {
        if (draft.saving) return;
        draft.saving = true;
        updateDisabledButtons();
        const saved = await post('add_task', {
            start: clock(draft.start), end: clock(draft.end),
            duration: draft.duration, title: draft.title.trim()
        });
        if (!saved && draft) {
            draft.saving = false;
            updateDisabledButtons();
        }
    }

    // Pause und Weiter betreffen immer die aktuelle Aufgabe, also auch dorthin springen.
    function postForCurrentTask(action) {
        select((openTask() || timedTasks().pop()).id);
        post(action);
    }

    const ACTIONS = {
        begin: () => post('start'),
        next: () => post('start'),
        pause: () => postForCurrentTask('pause'),
        resume: () => postForCurrentTask('resume'),
        add: draftAfterLast,
        insert: saveDraft,
        cancel: () => { draft = null; render(); }
    };

    // --- Darstellung ---

    const icon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;

    function currentButtons() {
        if (draft) return [['cancel', texts['common.cancel']], ['insert', t('insert'), 'check', true]];
        if (!isToday()) return [['add', t('add'), 'plus', true]];
        const open = openTask();
        if (!open && !timedTasks().length) return [['begin', t('begin'), 'play', true]];
        const first = open && open.running ? ['pause', t('pause'), 'pause'] : ['resume', t('resume'), 'play'];
        return [first, ['next', t('next'), 'plus', true, true]];
    }

    // Buttons, die gerade nichts bewirken würden
    function isActionDisabled(action) {
        if (action === 'insert') return draftSpan() === 0 || !!draft.saving;
        if (action === 'next') {
            const open = openTask();
            if (!open) return false;
            return (open.paused ? durationOf(open) : endOf(open) - open.start) < 1;
        }
        return false;
    }

    function updateDisabledButtons() {
        el.actions.querySelectorAll('button').forEach((button) => {
            button.disabled = isActionDisabled(button.dataset.action);
        });
    }

    function renderButtons() {
        const buttons = currentButtons();
        const key = buttons.map((b) => b[0]).join();
        if (el.actions.dataset.key === key) {
            updateDisabledButtons();
            return;
        }
        el.actions.dataset.key = key;
        el.actions.replaceChildren(...buttons.map(([action, label, iconName, primary, round]) => {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = `btn task-action${primary ? ' btn-primary' : ''}${round ? ' is-round' : ''}`;
            button.dataset.action = action;
            button.innerHTML = iconName ? icon(iconName) : '';
            if (round) button.setAttribute('aria-label', label);
            else button.append(label);
            button.addEventListener('click', () => {
                commitTitle();
                // iOS lässt den Fokus im Zeitfeld; das Ende würde dann nicht aktualisiert
                [el.start, el.end].forEach((input) => input.blur());
                ACTIONS[action]();
            });
            return button;
        }));
        updateDisabledButtons();
    }

    function describe(task) {
        const time = task.start === null
            ? t('untimed')
            : `${clock(task.start)} ${t('to')} ${isOpen(task) && !task.paused ? t('now') : clock(shownEndOf(task))}`;
        const status = task.running ? `, ${t('running')}` : task.paused ? `, ${t('paused')}` : '';
        return `${task.title || t('untitled')}, ${time}${status}`;
    }

    function createBlock(task) {
        const block = document.createElement('button');
        block.type = 'button';
        block.className = 'task-block';
        const width = task.start === null ? task.duration : shownEndOf(task) - task.start;
        block.style.flexGrow = String(Math.max(width, 1));
        const selected = !draft && task.id === selectedId;
        block.classList.toggle('is-open', isOpen(task) && isToday());
        block.classList.toggle('is-paused', task.paused);
        block.classList.toggle('is-selected', selected);
        block.setAttribute('aria-pressed', String(selected));
        block.setAttribute('aria-label', describe(task));
        if (task.paused) block.innerHTML = icon('pause');
        block.addEventListener('click', () => select(task.id));
        return block;
    }

    function createGap(start, end) {
        const free = end > start && !draft;
        const gap = document.createElement(free ? 'button' : 'span');
        gap.className = 'task-gap';
        if (free) {
            gap.type = 'button';
            gap.setAttribute('aria-label', `${t('insert_here')}, ${clock(start)} ${t('to')} ${clock(end)}`);
            gap.addEventListener('click', () => startDraft(start, end));
        }
        return gap;
    }

    function createDraftBlock() {
        const block = document.createElement('span');
        block.className = 'task-block is-draft is-selected';
        block.style.flexGrow = String(Math.max(draftSpan(), 30));
        return block;
    }

    function renderBlocks() {
        const key = JSON.stringify([
            state.selected_date, selectedId, draft && [draft.start, draft.end],
            state.tasks.map((task) => [task.id, task.title, task.start, task.running ? nowMinute() : shownEndOf(task),
                task.running, task.paused, task.start === null && task.duration])
        ]);
        if (el.blocks.dataset.key === key) return;
        const hadFocus = el.blocks.contains(document.activeElement);
        const keepScroll = el.blocks.dataset.selection === `${state.selected_date}/${selectedId}/${!!draft}`;
        const scroll = el.blocks.scrollLeft;
        el.blocks.dataset.key = key;
        el.blocks.dataset.selection = `${state.selected_date}/${selectedId}/${!!draft}`;

        const nodes = [];
        let draftPlaced = !draft;
        let previous = null;
        const separate = (node) => {
            if (nodes.length) nodes.push(node);
        };
        state.tasks.forEach((task) => {
            if (!draftPlaced && task.start !== null && draft.start !== null && draft.start < task.start) {
                separate(createGap(0, 0));
                nodes.push(createDraftBlock());
                draftPlaced = true;
            }
            if (task.start === null) {
                separate(createGap(0, 0));
            } else if (previous) {
                separate(createGap(endOf(previous), task.start));
            } else {
                const gap = createGap(Math.max(0, task.start - 60), task.start);
                gap.classList.toggle('is-edge', !nodes.length);
                nodes.push(gap);
            }
            nodes.push(createBlock(task));
            if (task.start !== null) previous = task;
        });
        if (!draftPlaced) {
            separate(createGap(0, 0));
            nodes.push(createDraftBlock());
        } else if (previous && !isOpen(previous)) {
            const end = endOf(previous);
            const gap = createGap(end, Math.min(end + 60, isToday() ? nowMinute() : DAY));
            gap.classList.add('is-edge');
            nodes.push(gap);
        }
        el.blocks.replaceChildren(...nodes);

        // Die Tippfläche darf höchstens ein Viertel der Nachbarblöcke überdecken.
        const hit = (node) => (node ? Math.min(GAP_HIT, node.offsetWidth / 4) : GAP_HIT);
        el.blocks.querySelectorAll('button.task-gap').forEach((gap) => {
            gap.style.setProperty('--hit-left', `${hit(gap.previousElementSibling)}px`);
            gap.style.setProperty('--hit-right', `${hit(gap.nextElementSibling)}px`);
        });

        const selected = el.blocks.querySelector('.is-selected');
        if (keepScroll || !selected) {
            el.blocks.scrollLeft = scroll;
        } else {
            el.blocks.scrollLeft = selected.offsetLeft + selected.offsetWidth / 2 - el.blocks.clientWidth / 2;
        }
        if (hadFocus && selected && selected.tagName === 'BUTTON') selected.focus({ preventScroll: true });
    }

    function setTimeField(input, value, label, disabled) {
        input.disabled = disabled;
        if (document.activeElement !== input) input.value = value === null ? '' : clock(value);
        input.parentElement.dataset.label = value === null ? label : '';
    }

    function renderCard() {
        const task = draft || selectedTask();
        el.card.classList.toggle('is-empty', !task);
        el.empty.hidden = !!task;
        el.empty.textContent = isToday() ? t('empty_today') : t('empty_day');
        if (!task) return;

        if (draft || document.activeElement !== el.title) {
            const title = draft ? draft.title : task.title;
            if (el.title.value !== title) el.title.value = title;
        }
        const active = !draft && isOpen(task) && isToday();
        el.title.placeholder = active ? t('title_placeholder') : t('title_placeholder_past');
        el.remove.hidden = !!draft;

        const untimed = !draft && task.start === null;
        const stale = !draft && isOpen(task) && !isToday();
        setTimeField(el.start, task.start, '–', untimed || stale);
        setTimeField(el.end, !draft && active && task.paused ? shownEndOf(task) : task.end, active ? t('now') : '–', untimed || stale);

        const value = draft ? draft.duration : durationOf(task);
        const limit = draft ? draftSpan() : maxDuration(task);
        el.duration.textContent = duration(value);
        el.duration.classList.toggle('is-paused', !draft && task.paused);
        el.duration.disabled = stale;
        el.less.disabled = stale || value <= 0;
        el.more.disabled = stale || value >= limit;
    }

    function renderTotals() {
        const minutes = dayMinutes();
        el.total.textContent = duration(minutes);
        const delta = (minutes - state.baseMinutes) / 60;
        const countsForTotal = state.current_max_hours_numeric > 0
            && state.selected_date.slice(0, 7) <= state.today.slice(0, 7);
        setHomeCards(
            state.month_hours_numeric + delta,
            state.total_hours_numeric + (countsForTotal ? delta : 0)
        );
    }

    function render() {
        renderBlocks();
        renderCard();
        renderButtons();
        renderTotals();
        el.elsewhere.hidden = !state.running_elsewhere || !isToday();
        el.elsewhere.textContent = t('running_elsewhere').replace('{name}', state.running_elsewhere || '');
    }

    function tick() {
        if (!state || document.hidden) return;
        const minute = nowMinute();
        if (minute === lastMinute) return;
        lastMinute = minute;
        if (minute >= DAY) {
            refresh();
        } else if (isToday()) {
            overviewCache.clear();
            render();
        }
    }

    // --- Dialoge ---

    // Fragt je vergessener Aufgabe nur einmal; nach dem Wegwischen erst beim nächsten Laden wieder
    function showStaleDialog() {
        const stale = state.stale_task;
        if (!stale) {
            el.staleDialog.close();
            return;
        }
        if (el.staleDialog.open || askedStaleId === stale.id) return;
        askedStaleId = stale.id;
        el.staleText.textContent = t('stale_text')
            .replace('{title}', () => stale.title || t('untitled'))
            .replace('{date}', formatGermanDate(stale.date))
            .replace('{time}', clock(stale.start));
        el.staleEnd.value = '';
        el.staleDialog.showModal();
    }

    function init() {
        const byId = (id) => document.getElementById(id);
        texts = JSON.parse(byId('task-texts').textContent);
        el = {
            blocks: byId('task-blocks'), card: byId('task-card'), empty: byId('task-empty'),
            title: byId('task-title'), remove: byId('task-delete'),
            start: byId('task-start'), end: byId('task-end'),
            duration: byId('task-duration'), durationInput: byId('task-duration-input'),
            less: byId('task-less'), more: byId('task-more'),
            actions: byId('task-actions'), total: byId('day-total'), elsewhere: byId('task-elsewhere'),
            deleteDialog: byId('taskDeleteModal'), staleDialog: byId('taskStaleModal'),
            staleText: byId('task-stale-text'), staleEnd: byId('task-stale-end')
        };

        el.title.addEventListener('input', () => {
            if (draft) {
                draft.title = el.title.value;
                return;
            }
            window.clearTimeout(titleTimer);
            titleTimer = window.setTimeout(commitTitle, 800);
        });
        el.title.addEventListener('blur', commitTitle);
        el.title.addEventListener('keydown', (event) => {
            if (event.key === 'Enter') el.title.blur();
        });

        [[el.start, 'start'], [el.end, 'end']].forEach(([input, field]) => {
            input.addEventListener('focus', () => { focusedEndMinute = nowMinute(); });
            input.addEventListener('blur', () => commitTime(input, field));
            // Beim Nachtragen sofort übernehmen, damit "Eintragen" ohne Umweg aktiv wird
            input.addEventListener('input', () => {
                if (draft) commitTime(input, field);
            });
            input.addEventListener('keydown', (event) => {
                if (event.key === 'Enter') input.blur();
            });
        });

        el.less.addEventListener('click', () => step(-30));
        el.more.addEventListener('click', () => step(30));
        el.duration.addEventListener('click', openDurationInput);
        el.durationInput.addEventListener('blur', () => closeDurationInput(true));
        el.durationInput.addEventListener('keydown', (event) => {
            if (event.key === 'Enter') el.durationInput.blur();
            if (event.key === 'Escape') closeDurationInput(false);
        });

        el.remove.addEventListener('click', () => { el.deleteDialog.showModal(); });
        byId('task-delete-confirm').addEventListener('click', () => {
            const task = selectedTask();
            el.deleteDialog.close();
            if (!task) return;
            window.clearTimeout(titleTimer);
            el.title.value = task.title;
            post('delete_task', { task_id: task.id });
        });
        byId('task-stale-form').addEventListener('submit', (event) => {
            event.preventDefault();
            if (!state.stale_task || !el.staleEnd.value) return;
            post('finish_stale', { task_id: state.stale_task.id, end: el.staleEnd.value.slice(0, 5) });
        });

        // Titel nicht verlieren, wenn die App während des Tippens geschlossen wird
        window.addEventListener('pagehide', commitTitle);
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) commitTitle();
            else refresh();
        });
        window.addEventListener('resize', () => {
            el.blocks.dataset.key = '';
            if (state) renderBlocks();
        });
        window.setInterval(tick, 1000);

        applyHomeState(JSON.parse(byId('home-state').textContent));
    }

    document.addEventListener('DOMContentLoaded', init);
    return { apply, flush };
})();
