document.addEventListener('DOMContentLoaded', () => {
  // Mobile burger menu
  const burgerBtn = document.getElementById('burgerBtn');
  const navMenu = document.getElementById('navMenu');

  if (burgerBtn && navMenu) {
    burgerBtn.addEventListener('click', () => {
      const isOpen = navMenu.classList.toggle('open');
      burgerBtn.innerHTML = isOpen
        ? '<i class="fa-solid fa-xmark"></i>'
        : '<i class="fa-solid fa-bars"></i>';
      document.body.style.overflow = isOpen ? 'hidden' : '';
    });

    navMenu.querySelectorAll('.nav-link').forEach((link) => {
      link.addEventListener('click', () => {
        navMenu.classList.remove('open');
        burgerBtn.innerHTML = '<i class="fa-solid fa-bars"></i>';
        document.body.style.overflow = '';
      });
    });
  }

  // Flash alerts dismiss
  document.querySelectorAll('.alert-close').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      const alertBox = e.target.closest('.alert');
      if (alertBox) {
        alertBox.style.opacity = '0';
        alertBox.style.transform = 'translateY(-10px)';
        setTimeout(() => alertBox.remove(), 250);
      }
    });
  });

  // Modals
  function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
      modal.classList.add('active');
      document.body.style.overflow = 'hidden';
    }
  }

  function closeAllModals() {
    document.querySelectorAll('.modal-overlay.active').forEach((m) => {
      m.classList.remove('active');
    });
    document.body.style.overflow = '';
  }

  document.querySelectorAll('[data-modal-close]').forEach((btn) => {
    btn.addEventListener('click', closeAllModals);
  });

  document.querySelectorAll('.modal-overlay').forEach((overlay) => {
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) closeAllModals();
    });
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeAllModals();
  });

  // Return car modal
  document.querySelectorAll('.btn-open-return-modal').forEach((btn) => {
    btn.addEventListener('click', () => {
      const bookingId = btn.getAttribute('data-booking-id');
      const number = btn.getAttribute('data-number');
      const client = btn.getAttribute('data-client');

      const form = document.getElementById('returnForm');
      const numEl = document.getElementById('returnBookingText');
      const clientEl = document.getElementById('returnClientText');

      if (form && bookingId) {
        form.action = `/bookings/${bookingId}/return`;
        if (numEl) numEl.textContent = number;
        if (clientEl) clientEl.textContent = client;
        openModal('returnModal');
      }
    });
  });

  // Cancel booking modal
  document.querySelectorAll('.btn-open-cancel-modal').forEach((btn) => {
    btn.addEventListener('click', () => {
      const bookingId = btn.getAttribute('data-booking-id');
      const number = btn.getAttribute('data-number');
      const carName = btn.getAttribute('data-car');

      const form = document.getElementById('cancelBookingForm');
      const numEl = document.getElementById('cancelBookingText');
      const carEl = document.getElementById('cancelCarText');

      if (form && bookingId) {
        form.action = `/bookings/${bookingId}/cancel`;
        if (numEl) numEl.textContent = number;
        if (carEl) carEl.textContent = carName;
        openModal('cancelBookingModal');
      }
    });
  });

  // Delete / decommission car modal
  document.querySelectorAll('.btn-open-delete-car-modal').forEach((btn) => {
    btn.addEventListener('click', () => {
      const carId = btn.getAttribute('data-car-id');
      const name = btn.getAttribute('data-name');
      const plate = btn.getAttribute('data-plate');

      const form = document.getElementById('deleteCarForm');
      const nameEl = document.getElementById('deleteCarName');
      const plateEl = document.getElementById('deleteCarPlate');

      if (form && carId) {
        form.action = `/fleet/delete/${carId}`;
        if (nameEl) nameEl.textContent = name;
        if (plateEl) plateEl.textContent = plate;
        openModal('deleteCarModal');
      }
    });
  });

  // Rental price & days calculator
  const carSelect = document.getElementById('carSelect');
  const startDateInput = document.getElementById('startDate');
  const endDateInput = document.getElementById('endDate');

  const daysDisplay = document.getElementById('calcDays');
  const rateDisplay = document.getElementById('calcRate');
  const totalDisplay = document.getElementById('calcTotal');
  const depositDisplay = document.getElementById('calcDeposit');

  function calculateBookingCost() {
    if (!carSelect || !startDateInput || !endDateInput) return;

    const selectedOption = carSelect.options[carSelect.selectedIndex];
    const rate = parseFloat(selectedOption?.getAttribute('data-rate') || 0);
    const deposit = parseFloat(selectedOption?.getAttribute('data-deposit') || 0);

    const startVal = startDateInput.value;
    const endVal = endDateInput.value;

    let days = 0;
    if (startVal && endVal) {
      const d1 = new Date(startVal);
      const d2 = new Date(endVal);
      if (d2 >= d1) {
        const diffTime = d2 - d1;
        days = Math.max(1, Math.ceil(diffTime / (1000 * 60 * 60 * 24)));
      }
    }

    const total = days * rate;
    if (daysDisplay) daysDisplay.textContent = `${days} діб`;
    if (rateDisplay) rateDisplay.textContent = `${rate.toFixed(2)} грн`;
    if (totalDisplay) totalDisplay.textContent = `${total.toFixed(2)} грн`;
    if (depositDisplay) depositDisplay.textContent = `${deposit.toFixed(2)} грн`;
  }

  if (carSelect && startDateInput && endDateInput) {
    carSelect.addEventListener('change', calculateBookingCost);
    startDateInput.addEventListener('change', calculateBookingCost);
    endDateInput.addEventListener('change', calculateBookingCost);
    calculateBookingCost();
  }

  // Client type toggle
  const clientTypeRadios = document.querySelectorAll('input[name="client_type"]');
  const existingClientBox = document.getElementById('existingClientBox');
  const newClientBox = document.getElementById('newClientBox');

  if (clientTypeRadios.length > 0 && existingClientBox && newClientBox) {
    clientTypeRadios.forEach((radio) => {
      radio.addEventListener('change', (e) => {
        if (e.target.value === 'new') {
          existingClientBox.style.display = 'none';
          newClientBox.style.display = 'block';
        } else {
          existingClientBox.style.display = 'block';
          newClientBox.style.display = 'none';
        }
      });
    });
  }
});
