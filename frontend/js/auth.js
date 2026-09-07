// ── Petlyo Auth (Neon Auth) ────────────────────────────────────────────────────

import { createAuthClient } from 'https://esm.sh/@neondatabase/neon-js/auth';

const NEON_AUTH_URL = 'https://ep-patient-meadow-aum79nsp.neonauth.c-10.us-east-1.aws.neon.tech/neondb/auth';

let sb = null;
try {
  sb = createAuthClient(NEON_AUTH_URL);
} catch(e) {
  console.error('Neon Auth failed to init:', e);
}

const ROLE_KEY = 'petlyo_role';

let isSignUp = true;
let authRole = 'owner';

const modal      = document.getElementById('modal-auth');
const btnAuth    = document.getElementById('btn-auth');
const btnStart   = document.getElementById('btn-get-started');
const authClose  = document.getElementById('auth-close');
const authTitle  = document.getElementById('auth-title');
const authSub    = document.getElementById('auth-sub');
const authSubmit = document.getElementById('auth-submit');
const toggleBtn  = document.getElementById('auth-toggle-btn');
const toggleP    = document.querySelector('.auth-toggle');
const errorEl    = document.getElementById('auth-error');
const emailEl    = document.getElementById('auth-email');
const passEl     = document.getElementById('auth-password');
const navUser    = document.getElementById('nav-user');
const navAvatar  = document.getElementById('nav-avatar');
const navName    = document.getElementById('nav-dropdown-name');
const navRole    = document.getElementById('nav-dropdown-role');
const btnLogout  = document.getElementById('btn-logout');
const rolePicker = document.getElementById('auth-role-picker');

// ── Open / close ──────────────────────────────────────────────────────────────
function openAuth() {
  modal.style.display = 'flex';
  modal.classList.add('open');
  setTimeout(() => emailEl?.focus(), 100);
}

function closeAuth() {
  modal.classList.remove('open');
  setTimeout(() => { modal.style.display = 'none'; }, 200);
  errorEl.style.display = 'none';
  if (emailEl) emailEl.value = '';
  if (passEl)  passEl.value  = '';
}

btnAuth?.addEventListener('click', openAuth);
authClose?.addEventListener('click', closeAuth);
modal?.addEventListener('click', e => { if (e.target === modal) closeAuth(); });

// ── Role picker ───────────────────────────────────────────────────────────────
document.querySelectorAll('.auth-role-card').forEach(card => {
  card.addEventListener('click', () => {
    document.querySelectorAll('.auth-role-card').forEach(c => c.classList.remove('selected'));
    card.classList.add('selected');
    authRole = card.dataset.role;
  });
});

// ── Toggle sign-up / sign-in ──────────────────────────────────────────────────
function setMode(signup) {
  isSignUp = signup;
  errorEl.style.display = 'none';
  if (signup) {
    authTitle.textContent  = 'Create your account';
    authSub.textContent    = 'Save your pet profile and find your perfect sitter.';
    authSubmit.textContent = 'Create account';
    toggleBtn.textContent  = 'Sign in';
    toggleP.childNodes[0].textContent = 'Already have an account? ';
    if (rolePicker) rolePicker.style.display = 'block';
  } else {
    authTitle.textContent  = 'Welcome back';
    authSub.textContent    = 'Sign in to your Petlyo account.';
    authSubmit.textContent = 'Sign in';
    toggleBtn.textContent  = 'Create one';
    toggleP.childNodes[0].textContent = "Don't have an account? ";
    if (rolePicker) rolePicker.style.display = 'none';
  }
}

toggleBtn?.addEventListener('click', () => setMode(!isSignUp));

// ── Submit ────────────────────────────────────────────────────────────────────
authSubmit?.addEventListener('click', async () => {
  if (!sb) { showError('Auth service unavailable. Please refresh the page.'); return; }

  const email    = (emailEl?.value || '').trim();
  const password = passEl?.value || '';

  if (!email || !email.includes('@')) { showError('Please enter a valid email.'); return; }
  if (password.length < 6)            { showError('Password must be at least 6 characters.'); return; }

  authSubmit.textContent = 'Please wait…';
  authSubmit.disabled    = true;
  errorEl.style.display  = 'none';

  try {
    // Ensure no stale session from a different account lingers — signUp/signIn
    // don't reliably replace an already-active session otherwise.
    await sb.signOut().catch(() => {});

    if (isSignUp) {
      const { data, error } = await sb.signUp.email({ email, password, name: email });
      if (error) { showError(friendlyError(error.message)); return; }

      if (data?.user) {
        setRole(email, authRole);
        updateNavUser(data.user, authRole);
        closeAuth();
      } else {
        // Show "check email" state
        document.querySelector('.auth-form').style.display = 'none';
        document.querySelector('.auth-toggle').style.display = 'none';
        document.getElementById('auth-role-picker').style.display = 'none';
        authTitle.textContent = '✉️ Check your email';
        authSub.textContent   = `We sent a confirmation link to ${email}. Click it, then come back here and sign in.`;
        authSub.style.fontSize = '1rem';
        setRole(email, authRole);
      }
    } else {
      const { data, error } = await sb.signIn.email({ email, password });
      if (error) { showError(friendlyError(error.message)); return; }
      const role = getRole(email);
      updateNavUser(data.user, role);
      closeAuth();
    }
  } catch (e) {
    showError(friendlyError(e?.message) || 'Something went wrong. Please try again.');
  } finally {
    authSubmit.textContent = isSignUp ? 'Create account' : 'Sign in';
    authSubmit.disabled    = false;
  }
});

// ── Sign out ──────────────────────────────────────────────────────────────────
btnLogout?.addEventListener('click', async () => {
  await sb.signOut();
  navUser.style.display = 'none';
  btnAuth.style.display = 'inline-flex';
  if (btnStart) btnStart.style.display = 'inline-flex';
  document.getElementById('nav-dropdown').style.display = 'none';
  document.getElementById('nav-link-sitter-dashboard').style.display = 'none';
  document.getElementById('nav-link-my-bookings').style.display = 'none';
});

// ── Role (display-only, not part of the auth provider) ─────────────────────────
function setRole(email, role) {
  try { localStorage.setItem(`${ROLE_KEY}:${email}`, role); } catch (e) {}
}
function getRole(email) {
  try { return localStorage.getItem(`${ROLE_KEY}:${email}`) || 'owner'; } catch (e) { return 'owner'; }
}

// ── Nav avatar dropdown ───────────────────────────────────────────────────────
navAvatar?.addEventListener('click', e => {
  e.stopPropagation();
  const dd = document.getElementById('nav-dropdown');
  dd.style.display = dd.style.display === 'block' ? 'none' : 'block';
});
document.addEventListener('click', e => {
  if (!navUser?.contains(e.target)) {
    const dd = document.getElementById('nav-dropdown');
    if (dd) dd.style.display = 'none';
  }
});

// ── Update nav after login ────────────────────────────────────────────────────
function updateNavUser(user, role) {
  const email    = user?.email || '';
  const initials = email.slice(0, 2).toUpperCase();
  if (navAvatar) navAvatar.textContent = initials;
  if (navName)   navName.textContent   = email;
  if (navRole)   navRole.textContent   = role === 'sitter' ? '🐾 Sitter' : '🏠 Pet Owner';
  if (navUser)   navUser.style.display = 'flex';
  if (btnAuth)   btnAuth.style.display = 'none';
  if (btnStart)  btnStart.style.display = 'none';

  const dashLink = document.getElementById('nav-link-sitter-dashboard');
  const bookLink = document.getElementById('nav-link-my-bookings');
  if (dashLink) dashLink.style.display = role === 'sitter' ? 'block' : 'none';
  if (bookLink) bookLink.style.display = role === 'sitter' ? 'none' : 'block';
}

function friendlyError(msg) {
  const m = (msg || '').toLowerCase();
  if (m.includes('rate limit') || m.includes('too many'))
    return 'Too many attempts — please wait a few minutes and try again.';
  if (m.includes('invalid') && (m.includes('password') || m.includes('credentials') || m.includes('login')))
    return 'Wrong email or password. Check and try again.';
  if (m.includes('already') && (m.includes('exist') || m.includes('registered')))
    return 'This email is already registered. Try signing in instead.';
  if (m.includes('not verified') || m.includes('not confirmed'))
    return 'Please confirm your email first — check your inbox.';
  return msg;
}

function showError(msg) {
  if (errorEl) {
    errorEl.textContent   = msg;
    errorEl.style.display = 'block';
  }
}

export { sb, getRole };

// ── Bridge for plain (non-module) scripts, e.g. the sitter application form ────
window.petlyoSignUpSitter = async function (email, password) {
  if (!sb) return { error: 'Auth service unavailable.' };
  try {
    await sb.signOut().catch(() => {});
    const { data, error } = await sb.signUp.email({ email, password, name: email });
    if (error) return { error: friendlyError(error.message) };
    if (data?.user) {
      setRole(email, 'sitter');
      updateNavUser(data.user, 'sitter');
    }
    return { data };
  } catch (e) {
    return { error: friendlyError(e?.message) || 'Something went wrong.' };
  }
};

// ── Restore session on page load ──────────────────────────────────────────────
(async () => {
  if (!sb) return;
  try {
    const { data: session } = await sb.getSession();
    if (session?.user) {
      const role = getRole(session.user.email);
      updateNavUser(session.user, role);
    }
  } catch (e) {}
})();
