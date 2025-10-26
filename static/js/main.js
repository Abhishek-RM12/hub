document.addEventListener('DOMContentLoaded', function() {
  const socket = io();

  socket.on('connect', () => {
    console.log('Socket connected');
  });

  socket.on('new_alert', function(data) {
    // Prepend new alert to alerts list
    const container = document.getElementById('alerts');
    if (!container) return;

    const card = document.createElement('div');
    card.className = 'alert-card ' + data.priority.toLowerCase();

    const meta = document.createElement('div');
    meta.className = 'meta';
    meta.innerHTML = `<span class="pri">${data.priority}</span><span class="time">${new Date(data.timestamp).toLocaleString()}</span>`;

    const h3 = document.createElement('h3');
    h3.textContent = data.title;

    const p = document.createElement('p');
    p.textContent = data.body;

    card.appendChild(meta);
    card.appendChild(h3);
    card.appendChild(p);

    // Insert at top
    const list = container.querySelector('.alerts-list');
    if (list) list.prepend(card);
    else container.prepend(card);
    // Optionally show a small highlight animation
    card.animate([{opacity:0, transform:'translateY(-6px)'},{opacity:1, transform:'translateY(0)'}], {duration:260});
  });
});
document.addEventListener('DOMContentLoaded', () => {
  const deleteBtns = document.querySelectorAll('.delete-account');

  deleteBtns.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      if (confirm('Are you sure you want to permanently delete your account? This action cannot be undone.')) {
        // Send POST request to delete account
        fetch('/delete_account', { method: 'POST' })
          .then(res => res.json())
          .then(data => {
            alert(data.message);
            if (data.success) window.location.href = '/';
          })
          .catch(err => console.error(err));
      }
    });
  });
});
// Toggle profile dropdown on click
document.addEventListener('DOMContentLoaded', () => {
    const profileDropdown = document.querySelector('.profile-dropdown');
    const profileCircle = profileDropdown.querySelector('.profile-circle');

    profileCircle.addEventListener('click', (e) => {
        e.stopPropagation(); // Prevent click from bubbling
        profileDropdown.classList.toggle('open');
    });

    // Close dropdown if clicked outside
    document.addEventListener('click', () => {
        profileDropdown.classList.remove('open');
    });
});
