// Färbt die Karte "Insgesamt": je mehr Plus- oder Minusstunden, desto kräftiger.
// Die Farben selbst stehen in design.css.
const FULL_COLOR_HOURS = { positive: 30, negative: 50 };

function setDynamicCardBackground() {
  const card = document.getElementById('total-hours-card');
  if (!card) return;
  const totalHours = parseFloat(card.getAttribute('data-hours'));
  if (isNaN(totalHours)) return;

  const fullAt = totalHours < 0 ? FULL_COLOR_HOURS.negative : FULL_COLOR_HOURS.positive;
  card.style.setProperty('--level', Math.min(Math.abs(totalHours) / fullAt, 1).toFixed(3));
  card.classList.toggle('is-positive', totalHours > 0);
  card.classList.toggle('is-negative', totalHours < 0);
}

// Function to set progress bar for month card
function setMonthProgress() {
  const monthCard = document.getElementById('month-card');
  const currentHours = parseFloat(monthCard.getAttribute('data-current-hours'));
  const maxHours = parseFloat(monthCard.getAttribute('data-max-hours'));
  
  const progressBar = monthCard.querySelector('.progress-background');
  
  if (maxHours > 0) {
    const progressPercentage = Math.min((currentHours / maxHours) * 100, 100);
    progressBar.style.width = `${progressPercentage}%`;
  } else {
    progressBar.style.width = '0%';
  }
}

// Set the background color and progress when page loads
document.addEventListener('DOMContentLoaded', function() {
  setDynamicCardBackground();
  setMonthProgress();
});
