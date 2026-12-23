let usernameDebounceTimer = null;

function setFieldValid(field, valid) {
  field.classList.toggle('is-valid', valid);
  field.classList.toggle('is-invalid', !valid);
}

function validateUsername() {
  const inputField = document.getElementById('username_input');
  if (!inputField) return;

  // Ausstehende Prüfung verwerfen, sonst überschreibt ihr Ergebnis die aktuelle Eingabe
  clearTimeout(usernameDebounceTimer);

  const usernameInput = inputField.value;
  const usernameCheck = document.getElementById('usernameCheck');
  const usernameX = document.getElementById('usernameX');
  const usernameAvailable = document.getElementById('usernameAvailable');
  const usernameNotAvailable = document.getElementById('usernameNotAvailable');

  if (usernameInput.length === 0) {
    setFieldValid(inputField, false);
    usernameCheck.style.display = 'none';
    usernameX.style.display = 'none';
    usernameAvailable.style.display = 'none';
    usernameNotAvailable.style.display = 'none';
    return;
  }

  // Muss zu constants.py passen: ^[a-zA-Z0-9_.-]{3,30}$
  if (!/^[a-zA-Z0-9_.-]{3,30}$/.test(usernameInput)) {
    setFieldValid(inputField, false);
    usernameCheck.style.display = 'none';
    usernameX.style.display = 'inline';
    usernameAvailable.style.display = 'none';
    usernameNotAvailable.textContent = usernameNotAvailable.dataset.invalidMessage;
    usernameNotAvailable.style.display = 'inline';
    return;
  }

  usernameDebounceTimer = setTimeout(() => {
    checkUsernameExists(usernameInput)
      .then(exists => {
        if (inputField.value !== usernameInput) return;
        if (exists) {
          setFieldValid(inputField, false);
          usernameCheck.style.display = 'none';
          usernameX.style.display = 'inline';
          usernameAvailable.style.display = 'none';
          usernameNotAvailable.textContent = usernameNotAvailable.dataset.message;
          usernameNotAvailable.style.display = 'inline';
        } else {
          setFieldValid(inputField, true);
          usernameCheck.style.display = 'inline';
          usernameX.style.display = 'none';
          usernameAvailable.style.display = 'inline';
          usernameNotAvailable.style.display = 'none';
        }
      })
      .catch(error => {
        console.error('Error:', error);
      });
  }, 300); // 300ms Debounce schont das Rate-Limit
}

function validatePassword(index) {
  const inputField = document.getElementById(`password_input_${index}`);
  if (!inputField) return;

  const passwordInput = inputField.value;
  let passwordCheck = document.getElementById('firstPWCheck');
  let passwordX = document.getElementById('firstPWX');
  const passwordNotTheSame = document.getElementById('passwordNotTheSame');

  if (index === 2) {
    passwordCheck = document.getElementById('secondPWCheck');
    passwordX = document.getElementById('secondPWX');
  }

  if (passwordInput.length === 0) {
    setFieldValid(inputField, false);
    passwordCheck.style.display = 'none';
    passwordX.style.display = 'none';
  } else if (passwordInput.length >= 10) {
    setFieldValid(inputField, true);
    passwordCheck.style.display = 'inline';
    passwordX.style.display = 'none';
  } else {
    setFieldValid(inputField, false);
    passwordCheck.style.display = 'none';
    passwordX.style.display = 'inline';
  }

  if (index === 1) {
    validatePassword(2);
  }

  if (index === 2) {
    const firstPasswordInput = document.getElementById('password_input_1')?.value || '';
    if (passwordInput.length >= 10 && passwordInput === firstPasswordInput) {
      setFieldValid(inputField, true);
      passwordCheck.style.display = 'none';
      passwordX.style.display = 'none';
      passwordNotTheSame.style.display = 'none';
    } else {
      setFieldValid(inputField, false);
      passwordCheck.style.display = 'none';
      passwordX.style.display = 'inline';
      passwordNotTheSame.style.display = 'inline';
    }
  }
}

let lastUsernameValue = undefined;
let lastPassword1Value = undefined;
let lastPassword2Value = undefined;

function watchInputs() {
  const usernameEl = document.getElementById('username_input');
  const pw1El = document.getElementById('password_input_1');
  const pw2El = document.getElementById('password_input_2');

  // Beendet die Funktion sauber auf allen Seiten außer /register
  if (!usernameEl || !pw1El || !pw2El) {
    return;
  }

  usernameEl.addEventListener('input', () => {
    const currentUsernameValue = usernameEl.value;
    if (currentUsernameValue !== lastUsernameValue) {
      validateUsername();
      lastUsernameValue = currentUsernameValue;
    }
  });

  pw1El.addEventListener('input', () => {
    const currentPassword1Value = pw1El.value;
    if (currentPassword1Value !== lastPassword1Value) {
      validatePassword(1);
      lastPassword1Value = currentPassword1Value;
    }
  });

  pw2El.addEventListener('input', () => {
    const currentPassword2Value = pw2El.value;
    if (currentPassword2Value !== lastPassword2Value) {
      validatePassword(2);
      lastPassword2Value = currentPassword2Value;
    }
  });
}

async function checkUsernameExists(username) {
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
  const response = await fetch('/api/check-existence', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': csrfToken || ''
    },
    body: JSON.stringify({
      type: 'username',
      value: username
    })
  });

  // Fehler (z.B. Rate-Limit) nicht als "verfügbar" werten
  if (!response.ok) {
    throw new Error(`Username check failed: ${response.status}`);
  }

  const data = await response.json();
  return data.exists;
}

document.addEventListener('DOMContentLoaded', watchInputs);