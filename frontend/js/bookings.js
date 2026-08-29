// ─── Petlyo Bookings — real sitter directory, requests, and chat ─────────────

import { sb, getRole } from './auth.js';

const BACKEND = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
  ? 'http://localhost:8000'
  : '/api';

let currentSitters   = [];
let currentRspSitter = null;
let currentChatBookingId = null;
let chatPollTimer    = null;

async function currentUser() {
  try {
    const { data } = await sb.getSession();
    if (!data?.user?.email) return null;
    return { email: data.user.email, role: getRole(data.user.email) };
  } catch {
    return null;
  }
}

// ── Directory ────────────────────────────────────────────────────────────────

function renderRealSitterCard(s) {
  const initials = (s.name || '?').split(' ').map(w => w[0]).slice(0, 2).join('').toUpperCase();
  const specialties = (s.specialties || []).slice(0, 3).map(sp =>
    `<span class="specialty-tag">${sp}</span>`
  ).join('');
  const hasScore = typeof s.matchScore === 'number';

  return `
    <article class="sitter-card">
      <div class="sitter-card-header">
        <div class="sitter-avatar" style="background:#1D9E75">${initials}</div>
        <div class="sitter-card-meta">
          <div class="sitter-card-top">
            <h3 class="sitter-card-name">${s.name}</h3>
            ${hasScore ? `<div class="sitter-score"><span class="score-value">${s.matchScore}%</span><span class="score-label">match</span></div>` : ''}
          </div>
          <p class="sitter-location">${s.city || 'Location not set'}</p>
          <div class="sitter-meta-row">
            <span>${s.experience || '—'}</span>
            <span class="dot">·</span>
            <span>€${s.rate_per_day || '—'}/day</span>
          </div>
          <div class="specialty-tags">${specialties}</div>
        </div>
      </div>
      ${hasScore ? `<p class="sitter-reason"><span class="reason-label">Why they match</span>${s.matchReason || ''}</p>` : ''}
      <button class="btn btn-outline sitter-card-btn" data-id="${s.id}">View profile →</button>
    </article>
  `;
}

async function loadDirectory() {
  const grid  = document.getElementById('sitters-grid');
  const empty = document.getElementById('sitters-empty');
  if (!grid) return;

  try {
    const res = await fetch(`${BACKEND}/sitters`);
    currentSitters = await res.json();
  } catch {
    currentSitters = [];
  }

  if (!currentSitters.length) {
    grid.innerHTML = '';
    if (empty) empty.style.display = 'block';
    document.getElementById('sitters-all-title').style.display = 'none';
    document.getElementById('sitters-ai-section').style.display = 'none';
    document.getElementById('sitters-ai-prompt').style.display = 'none';
    return;
  }
  if (empty) empty.style.display = 'none';
  document.getElementById('sitters-all-title').style.display = 'block';

  grid.innerHTML = currentSitters.map(renderRealSitterCard).join('');
  wireSitterCardButtons(grid);

  loadAIMatches();
}

function wireSitterCardButtons(container) {
  container.querySelectorAll('.sitter-card-btn').forEach(btn => {
    btn.addEventListener('click', () => openProfile(parseInt(btn.dataset.id)));
  });
}

async function loadAIMatches() {
  const section = document.getElementById('sitters-ai-section');
  const prompt  = document.getElementById('sitters-ai-prompt');
  const grid    = document.getElementById('sitters-ai-grid');

  const pet = (typeof state !== 'undefined') ? state.petData : null;
  if (!pet?.petName) {
    section.style.display = 'none';
    prompt.style.display  = 'block';
    return;
  }
  prompt.style.display = 'none';

  try {
    const res = await fetch(`${BACKEND}/match-sitters`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pet_data: pet }),
    });
    const ranked = await res.json();
    if (!Array.isArray(ranked) || !ranked.length) { section.style.display = 'none'; return; }

    document.getElementById('sitters-ai-petname').textContent = pet.petName;
    grid.innerHTML = ranked.slice(0, 3).map(renderRealSitterCard).join('');
    wireSitterCardButtons(grid);
    section.style.display = 'block';
  } catch {
    section.style.display = 'none';
  }
}

function openProfile(sitterId) {
  const s = currentSitters.find(x => x.id === sitterId);
  if (!s) return;
  currentRspSitter = s;

  const initials = (s.name || '?').split(' ').map(w => w[0]).slice(0, 2).join('').toUpperCase();
  document.getElementById('rsp-avatar').textContent    = initials;
  document.getElementById('rsp-name').textContent      = s.name;
  document.getElementById('rsp-location').textContent  = s.city || '—';
  document.getElementById('rsp-rate').textContent      = s.rate_per_day ? `€${s.rate_per_day}/day` : '—';
  document.getElementById('rsp-bio').textContent        = s.bio || '';
  document.getElementById('rsp-home-type').textContent  = s.home_type || '—';
  document.getElementById('rsp-experience').textContent = s.experience || '—';
  document.getElementById('rsp-presence').textContent   =
    s.presence === 'yes' ? 'Yes — works from home' :
    s.presence === 'mostly' ? 'Mostly' :
    s.presence === 'no' ? 'No — away most of the day' : '—';
  document.getElementById('rsp-availability').textContent = (s.availability || []).join(', ') || '—';

  const specEl = document.getElementById('rsp-specialties');
  specEl.innerHTML = (s.specialties || []).map(sp => `<span class="specialty-tag">${sp}</span>`).join('');

  showPage('sitter-profile');
}

// ── Booking request ──────────────────────────────────────────────────────────

document.getElementById('btn-rsp-request-stay')?.addEventListener('click', async () => {
  const user = await currentUser();
  if (!user) {
    showToast('Please sign in first to request a stay.');
    document.getElementById('btn-auth')?.click();
    return;
  }
  if (!currentRspSitter) return;

  document.getElementById('mb-sitter-name').textContent = `Requesting a stay with ${currentRspSitter.name}`;
  document.getElementById('mb-error').style.display = 'none';
  openModal('modal-booking');
});

document.getElementById('mb-cancel')?.addEventListener('click', () => closeModal('modal-booking'));
document.getElementById('modal-booking')?.addEventListener('click', e => {
  if (e.target === e.currentTarget) closeModal('modal-booking');
});

document.getElementById('mb-submit')?.addEventListener('click', async () => {
  const errorEl = document.getElementById('mb-error');
  errorEl.style.display = 'none';

  const petName = document.getElementById('mb-pet-name').value.trim();
  if (!petName) { errorEl.textContent = 'Please enter your pet\'s name.'; errorEl.style.display = 'block'; return; }

  const user = await currentUser();
  if (!user || !currentRspSitter) return;

  const submitBtn = document.getElementById('mb-submit');
  submitBtn.textContent = 'Sending…';
  submitBtn.disabled = true;

  try {
    const petRes = await fetch(`${BACKEND}/pets`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        owner_email: user.email,
        pet_name:    petName,
        species:     document.getElementById('mb-pet-species').value.trim(),
        breed:       '',
        notes:       '',
      }),
    });
    const pet = await petRes.json();

    await fetch(`${BACKEND}/bookings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        owner_email: user.email,
        sitter_id:   currentRspSitter.id,
        pet_id:      pet.id,
        start_date:  document.getElementById('mb-start-date').value || null,
        end_date:    document.getElementById('mb-end-date').value || null,
        note:        document.getElementById('mb-note').value.trim(),
      }),
    });

    closeModal('modal-booking');
    ['mb-pet-name', 'mb-pet-species', 'mb-start-date', 'mb-end-date', 'mb-note'].forEach(id => {
      document.getElementById(id).value = '';
    });
    showToast(`✓ Request sent to ${currentRspSitter.name}!`);
  } catch {
    errorEl.textContent = 'Something went wrong — please try again.';
    errorEl.style.display = 'block';
  } finally {
    submitBtn.textContent = 'Send request →';
    submitBtn.disabled = false;
  }
});

// ── Sitter dashboard ─────────────────────────────────────────────────────────

function statusPill(status) {
  const label = status === 'accepted' ? 'Accepted' : status === 'declined' ? 'Declined' : 'Pending';
  return `<span class="status-pill status-${status}">${label}</span>`;
}

function bookingCard({ id, petLabel, otherLabel, dateLabel, status, note }, actionsHtml) {
  return `
    <article class="sitter-card">
      <div class="sitter-card-header">
        <div class="sitter-card-meta">
          <div class="sitter-card-top">
            <h3 class="sitter-card-name">${petLabel}</h3>
            ${statusPill(status)}
          </div>
          <p class="sitter-location">${otherLabel}</p>
          <div class="sitter-meta-row"><span>${dateLabel}</span></div>
          ${note ? `<p class="sitter-reason" style="margin-top:8px">${note}</p>` : ''}
        </div>
      </div>
      <div class="modal-actions" style="justify-content:flex-start;margin-top:12px">${actionsHtml}</div>
    </article>
  `;
}

function dateRange(b) {
  if (!b.start_date && !b.end_date) return 'Dates not specified';
  return `${b.start_date || '?'} → ${b.end_date || '?'}`;
}

async function loadDashboard(email) {
  const reqEl  = document.getElementById('dash-requests');
  const reqEmpty = document.getElementById('dash-requests-empty');
  const bkEl   = document.getElementById('dash-bookings');
  const bkEmpty = document.getElementById('dash-bookings-empty');

  let bookings = [];
  try {
    const res = await fetch(`${BACKEND}/bookings?email=${encodeURIComponent(email)}&role=sitter`);
    bookings = await res.json();
  } catch { bookings = []; }

  const pending  = bookings.filter(b => b.status === 'pending');
  const accepted = bookings.filter(b => b.status === 'accepted');

  reqEmpty.style.display = pending.length ? 'none' : 'block';
  reqEl.innerHTML = pending.map(b => bookingCard({
    id: b.id, petLabel: `Pet #${b.pet_id}`, otherLabel: `Request from ${b.owner_email}`,
    dateLabel: dateRange(b), status: b.status, note: b.note,
  }, `
    <button class="btn btn-primary respond-btn" data-id="${b.id}" data-action="accept">Accept</button>
    <button class="btn btn-outline respond-btn" data-id="${b.id}" data-action="decline">Decline</button>
  `)).join('');

  bkEmpty.style.display = accepted.length ? 'none' : 'block';
  bkEl.innerHTML = accepted.map(b => bookingCard({
    id: b.id, petLabel: `Pet #${b.pet_id}`, otherLabel: `Owner: ${b.owner_email}`,
    dateLabel: dateRange(b), status: b.status, note: b.note,
  }, `<button class="btn btn-outline chat-btn" data-id="${b.id}" data-name="${b.owner_email}">💬 Message owner</button>`)).join('');

  reqEl.querySelectorAll('.respond-btn').forEach(btn => {
    btn.addEventListener('click', () => respondToBooking(parseInt(btn.dataset.id), btn.dataset.action, email));
  });
  bkEl.querySelectorAll('.chat-btn').forEach(btn => {
    btn.addEventListener('click', () => openChat(parseInt(btn.dataset.id), btn.dataset.name, email));
  });
}

async function respondToBooking(bookingId, action, sitterEmail) {
  try {
    await fetch(`${BACKEND}/bookings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ booking_id: bookingId, action }),
    });
    showToast(action === 'accept' ? '✓ Request accepted!' : 'Request declined.');
    loadDashboard(sitterEmail);
  } catch {
    showToast('Something went wrong — please try again.');
  }
}

// ── My bookings (owner) ──────────────────────────────────────────────────────

async function loadMyBookings(email) {
  const listEl  = document.getElementById('my-bookings-list');
  const emptyEl = document.getElementById('my-bookings-empty');

  let bookings = [];
  try {
    const res = await fetch(`${BACKEND}/bookings?email=${encodeURIComponent(email)}&role=owner`);
    bookings = await res.json();
  } catch { bookings = []; }

  emptyEl.style.display = bookings.length ? 'none' : 'block';
  listEl.innerHTML = bookings.map(b => bookingCard({
    id: b.id, petLabel: `Pet #${b.pet_id}`, otherLabel: `Sitter: ${b.sitter_email}`,
    dateLabel: dateRange(b), status: b.status, note: b.note,
  }, b.status === 'accepted'
      ? `<button class="btn btn-outline chat-btn" data-id="${b.id}" data-name="${b.sitter_email}">💬 Message sitter</button>`
      : ''
  )).join('');

  listEl.querySelectorAll('.chat-btn').forEach(btn => {
    btn.addEventListener('click', () => openChat(parseInt(btn.dataset.id), btn.dataset.name, email));
  });
}

// ── Chat ──────────────────────────────────────────────────────────────────────

function renderChatMessages(messages, myEmail) {
  const el = document.getElementById('booking-chat-messages');
  el.innerHTML = messages.map(m =>
    `<div class="msg ${m.sender_email === myEmail ? 'msg-user' : 'msg-ai'}">${m.content}</div>`
  ).join('');
  el.scrollTop = el.scrollHeight;
}

async function pollChat(myEmail) {
  if (!currentChatBookingId) return;
  try {
    const res = await fetch(`${BACKEND}/messages?booking_id=${currentChatBookingId}`);
    const messages = await res.json();
    renderChatMessages(messages, myEmail);
  } catch { /* silent — next poll will retry */ }
}

async function openChat(bookingId, otherLabel, myEmail) {
  currentChatBookingId = bookingId;
  document.getElementById('chat-with-name').textContent = otherLabel;
  document.getElementById('booking-chat-messages').innerHTML = '';
  openModal('modal-chat');

  await pollChat(myEmail);
  clearInterval(chatPollTimer);
  chatPollTimer = setInterval(() => pollChat(myEmail), 5000);
}

function closeChat() {
  closeModal('modal-chat');
  clearInterval(chatPollTimer);
  chatPollTimer = null;
  currentChatBookingId = null;
}

document.getElementById('booking-chat-close')?.addEventListener('click', closeChat);
document.getElementById('modal-chat')?.addEventListener('click', e => {
  if (e.target === e.currentTarget) closeChat();
});

async function sendChatMessage() {
  const input = document.getElementById('booking-chat-input');
  const text  = input.value.trim();
  if (!text || !currentChatBookingId) return;

  const user = await currentUser();
  if (!user) return;

  input.value = '';
  try {
    await fetch(`${BACKEND}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ booking_id: currentChatBookingId, sender_email: user.email, content: text }),
    });
    pollChat(user.email);
  } catch {
    showToast('Message failed to send — please try again.');
  }
}

document.getElementById('booking-chat-send')?.addEventListener('click', sendChatMessage);
document.getElementById('booking-chat-input')?.addEventListener('keydown', e => {
  if (e.key === 'Enter') sendChatMessage();
});

// ── Nav wiring ────────────────────────────────────────────────────────────────

document.querySelectorAll('[data-action="sitters"]').forEach(btn => {
  btn.addEventListener('click', () => { showPage('sitters'); loadDirectory(); });
});

document.getElementById('nav-link-sitter-dashboard')?.addEventListener('click', async () => {
  const user = await currentUser();
  if (!user) return;
  showPage('sitter-dashboard');
  loadDashboard(user.email);
});

document.getElementById('nav-link-my-bookings')?.addEventListener('click', async () => {
  const user = await currentUser();
  if (!user) return;
  showPage('my-bookings');
  loadMyBookings(user.email);
});
