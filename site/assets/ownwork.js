const form = document.getElementById('demo-form');
const status = document.getElementById('form-status');
const say = (text, kind) => { status.textContent = text; status.className = 'status ' + kind; };

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  if (!data.name.trim() || !data.company.trim() || !/^\S+@\S+\.\S+$/.test(data.email)) {
    say('Add your name, company and a valid work email.', 'err');
    return;
  }
  try {
    const res = await fetch('/api/demo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    const body = await res.json();
    if (!res.ok) throw new Error(body.error || 'Could not send.');
    say(body.message, 'ok');
    form.reset();
  } catch (error) {
    const saved = JSON.parse(localStorage.getItem('ownwork-demo-requests') || '[]');
    saved.push({ ...data, savedAt: new Date().toISOString() });
    localStorage.setItem('ownwork-demo-requests', JSON.stringify(saved));
    say('Server unreachable. Saved in this browser only. Nothing was sent.', 'err');
  }
});

const exit = document.querySelector('[data-exit]');
const note = document.querySelector('[data-exit-note]');
exit.addEventListener('click', () => {
  note.textContent = 'Sample only: models/, memory/, agents/, audit-log/ packed into ownwork-bundle.tar.';
});
