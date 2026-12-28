// Gemeinsames Verhalten aller <dialog>-Fenster und des Profilmenüs: Griff oben, Wegwischen
// nach unten, Klick daneben. Dazu Meldungen und Rückfragen im Design der App
// (statt alert() und confirm() des Browsers).

const SWIPE_START = 6;          // px, ab hier ist es ein Wischen und kein Tippen
const SWIPE_CLOSE = 0.3;        // Anteil der Fensterhöhe, ab dem Loslassen schließt
const SWIPE_CLOSE_SPEED = 0.5;  // px/ms, schnelles Wischen schließt auch auf kurzer Strecke
const SWIPE_IGNORE = "input[type=range], select, canvas, .drag-handle";

function syncPageScrollLock() {
    const hasOpenOverlay = document.querySelector("dialog[open], #profile-menu-btn[open]");
    document.body.classList.toggle("dialog-open", Boolean(hasOpenOverlay));
}

// Blendet ein Fenster mit der Animation der Klasse .closing aus und ruft danach done() auf
function closeOverlay(overlay, done) {
    if (overlay.classList.contains("closing")) return;
    const finish = () => {
        window.clearTimeout(timer);
        overlay.removeEventListener("animationend", onEnd);
        done();
        overlay.classList.remove("closing");
        setSwipe(overlay, 0);
    };
    const onEnd = (event) => {
        if (event.target === overlay && !event.pseudoElement) finish();
    };
    const timer = window.setTimeout(finish, 600); // falls keine Animation läuft
    overlay.addEventListener("animationend", onEnd);
    overlay.classList.add("closing");
}

// Verschiebt das Fenster; die Abdunklung dahinter wird im gleichen Maß heller
function setSwipe(overlay, distance) {
    const host = overlay.closest(".profile") || overlay;
    overlay.style.transform = distance ? `translateY(${distance}px)` : "";
    if (distance) host.style.setProperty("--swiped", Math.min(1, distance / overlay.offsetHeight));
    else host.style.removeProperty("--swiped");
}

function initSwipeToClose(overlay, close) {
    const handle = document.createElement("button");
    handle.type = "button";
    handle.className = "sheet-handle";
    handle.setAttribute("aria-label", document.body.dataset.close);
    overlay.prepend(handle);

    let swipe = null;
    let swallowClick = false;

    const begin = (x, y) => { swipe = { x, y, active: false, distance: 0, lastY: y, lastTime: performance.now(), speed: 0 }; };
    const move = (y) => {
        const now = performance.now();
        if (now > swipe.lastTime) swipe.speed = (y - swipe.lastY) / (now - swipe.lastTime);
        swipe.lastY = y;
        swipe.lastTime = now;
        swipe.distance = Math.max(0, y - swipe.y);
        overlay.classList.add("is-swiping");
        setSwipe(overlay, swipe.distance);
    };
    const end = (cancelled = false) => {
        const finished = swipe;
        swipe = null;
        overlay.classList.remove("is-swiping");
        if (!finished?.active) return;
        const speed = performance.now() - finished.lastTime < 100 ? finished.speed : 0;
        const far = finished.distance > overlay.offsetHeight * SWIPE_CLOSE;
        if (!cancelled && speed > -SWIPE_CLOSE_SPEED && (far || speed > SWIPE_CLOSE_SPEED)) close();
        else setSwipe(overlay, 0);
    };

    // Nur wischen, wenn unter dem Finger nichts mehr nach oben gescrollt werden kann
    const isScrolled = (target) => {
        for (let node = target; node; node = node.parentElement) {
            if (node.scrollTop > 0) return true;
            if (node === overlay) return false;
        }
        return false;
    };

    overlay.addEventListener("touchstart", (event) => {
        if (swipe) end(true);
        const usable = event.touches.length === 1 && handle.offsetParent !== null
            && !overlay.classList.contains("closing")
            && !event.target.closest(SWIPE_IGNORE) && !isScrolled(event.target);
        if (usable) begin(event.touches[0].clientX, event.touches[0].clientY);
    }, { passive: true });
    overlay.addEventListener("touchmove", (event) => {
        if (!swipe) return;
        const { clientX, clientY } = event.touches[0];
        if (!swipe.active) {
            const down = clientY - swipe.y;
            const sideways = Math.abs(clientX - swipe.x);
            if (Math.max(Math.abs(down), sideways) < SWIPE_START) return;
            if (down <= sideways || !event.cancelable) {
                swipe = null; // seitlich, nach oben oder der Browser scrollt schon
                return;
            }
            swipe.active = true;
            swipe.y = clientY; // ohne Sprung um die Anlaufstrecke
        }
        event.preventDefault();
        move(clientY);
    }, { passive: false });
    overlay.addEventListener("touchend", () => end());
    overlay.addEventListener("touchcancel", () => end(true));

    // Mit der Maus am Griff ziehen; ein Klick auf den Griff schließt ebenfalls
    handle.addEventListener("pointerdown", (event) => {
        swallowClick = false;
        if (event.pointerType !== "mouse" || event.button !== 0) return;
        handle.setPointerCapture(event.pointerId);
        begin(event.clientX, event.clientY);
    });
    handle.addEventListener("pointermove", (event) => {
        if (!swipe || event.pointerType !== "mouse") return;
        if (!swipe.active && event.clientY - swipe.y < SWIPE_START) return;
        swipe.active = swallowClick = true;
        move(event.clientY);
    });
    handle.addEventListener("pointerup", (event) => {
        if (event.pointerType === "mouse") end();
    });
    handle.addEventListener("click", () => {
        if (!swallowClick) close();
        swallowClick = false;
    });
}

function initDialog(dialog) {
    initSwipeToClose(dialog, () => dialog.close());
    dialog.addEventListener("close", syncPageScrollLock);
    // Escape und Zurück-Geste
    dialog.addEventListener("cancel", (event) => {
        if (event.target !== dialog) return; // z. B. abgebrochene Dateiauswahl
        event.preventDefault();
        dialog.close();
    });
    // Klick auf den abgedunkelten Hintergrund schließt; Klicks im Dialog treffen nie diesen Bereich
    dialog.addEventListener("pointerdown", (event) => {
        const box = dialog.getBoundingClientRect();
        const outside = event.clientX < box.left || event.clientX > box.right
            || event.clientY < box.top || event.clientY > box.bottom;
        if (event.target === dialog && outside) dialog.close();
    });
}

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("dialog").forEach(initDialog);
});

// Dialoge sitzen am Handy unten und rücken über die Bildschirmtastatur
window.visualViewport?.addEventListener("resize", liftAboveKeyboard);
window.visualViewport?.addEventListener("scroll", liftAboveKeyboard);

function liftAboveKeyboard() {
    const { height, offsetTop } = window.visualViewport;
    const covered = Math.max(0, Math.round(window.innerHeight - height - offsetTop));
    document.documentElement.style.setProperty("--keyboard", `${covered}px`);
}

const nativeShowModal = HTMLDialogElement.prototype.showModal;
const nativeClose = HTMLDialogElement.prototype.close;

HTMLDialogElement.prototype.showModal = function () {
    if (this.open) return;
    this.tabIndex = -1;
    nativeShowModal.call(this);
    // Der Browser fokussiert sonst den Griff und hebt ihn dadurch hervor
    if (document.activeElement?.matches("button")) this.focus();
    syncPageScrollLock();
};

HTMLDialogElement.prototype.close = function (value) {
    if (!this.open) return;
    // Tastatur schon während der Animation einfahren
    if (this.contains(document.activeElement)) document.activeElement.blur();
    closeOverlay(this, () => nativeClose.call(this, value));
};

function openMessageDialog(message, button = null) {
    return new Promise((resolve) => {
        const dialog = document.createElement("dialog");
        dialog.className = "dialog";
        dialog.setAttribute("role", "alertdialog");

        const header = document.createElement("div");
        header.className = "dialog-header";
        const text = document.createElement("h2");
        text.id = "message-dialog-text";
        text.textContent = message;
        header.append(text);
        dialog.append(header);
        dialog.setAttribute("aria-labelledby", text.id);

        if (button) {
            const actions = document.createElement("div");
            actions.className = "dialog-actions";
            const confirm = document.createElement("button");
            confirm.type = "button";
            confirm.className = `btn ${button.style}`;
            confirm.textContent = button.label;
            confirm.addEventListener("click", () => dialog.close("yes"));
            actions.append(confirm);
            dialog.append(actions);
        }

        initDialog(dialog);
        dialog.addEventListener("close", () => {
            dialog.remove();
            syncPageScrollLock();
            resolve(dialog.returnValue === "yes");
        });
        document.body.append(dialog);
        dialog.showModal();
    });
}

function showMessage(message) {
    return openMessageDialog(message);
}

function askConfirmation(message) {
    return openMessageDialog(message, { label: document.body.dataset.delete, style: "btn-danger" });
}
