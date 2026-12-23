// Gemeinsames Verhalten aller <dialog>-Fenster sowie Meldungen und Rückfragen
// im Design der App (statt alert() und confirm() des Browsers).

function syncPageScrollLock() {
    const hasOpenOverlay = document.querySelector("dialog[open], #profile-menu-btn[open]");
    document.body.classList.toggle("dialog-open", Boolean(hasOpenOverlay));
}

document.addEventListener("DOMContentLoaded", () => {
    const initDialog = (dialog) => {
        dialog.addEventListener("close", syncPageScrollLock);
        // Klick auf den abgedunkelten Hintergrund schließt; Klicks im Dialog treffen nie diesen Bereich
        dialog.addEventListener("pointerdown", (event) => {
            const box = dialog.getBoundingClientRect();
            const outside = event.clientX < box.left || event.clientX > box.right
                || event.clientY < box.top || event.clientY > box.bottom;
            if (event.target === dialog && outside) dialog.close();
        });
    };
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
HTMLDialogElement.prototype.showModal = function () {
    this.tabIndex = -1;
    nativeShowModal.call(this);
    // Der Browser fokussiert sonst den ersten Button und hebt ihn dadurch hervor
    if (document.activeElement?.matches("button")) this.focus();
    syncPageScrollLock();
};

function openMessageDialog(message, buttons) {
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
        dialog.setAttribute("aria-labelledby", text.id);

        const actions = document.createElement("div");
        actions.className = "dialog-actions";
        buttons.forEach(({ label, value, style }) => {
            const button = document.createElement("button");
            button.type = "button";
            button.className = `btn ${style || ""}`.trim();
            button.textContent = label;
            button.addEventListener("click", () => dialog.close(value));
            actions.append(button);
        });

        dialog.append(header, actions);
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
    return openMessageDialog(message, [
        { label: document.body.dataset.ok, value: "yes", style: "btn-primary" }
    ]);
}

function askConfirmation(message) {
    return openMessageDialog(message, [
        { label: document.body.dataset.cancel, value: "no" },
        { label: document.body.dataset.delete, value: "yes", style: "btn-danger" }
    ]);
}
