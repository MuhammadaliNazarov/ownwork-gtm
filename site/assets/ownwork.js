const form = document.getElementById('demo-form');
const status = document.getElementById('form-status');
const say = (text, kind) => { status.textContent = text; status.className = 'status ' + kind; };

let sending = false;
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (sending) return;  // one request at a time, so a double click can't record two leads
  const data = Object.fromEntries(new FormData(form));
  if (!data.name.trim() || !data.company.trim() || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(data.email)) {
    say('Add your name, company and a valid work email.', 'err');
    return;
  }
  sending = true;
  let res;
  try {
    res = await fetch('/api/demo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
  } catch (error) {
    say('Server unreachable. Nothing was sent and nothing was saved. Your details are still in the form; please try again.', 'err');
    sending = false;
    return;
  }
  const body = await res.json().catch(() => ({}));
  if (res.ok) {
    say(body.message || 'Request recorded.', 'ok');
    for (const [key, value] of Object.entries(data)) {  // clear only what was sent, not anything typed since
      if (key !== 'size' && form.elements[key] && form.elements[key].value === value) form.elements[key].value = '';
    }
  } else {
    say(body.error || `Could not record the request (${res.status}). Your details are still in the form.`, 'err');
  }
  sending = false;
});

const exit = document.querySelector('[data-exit]');
const note = document.querySelector('[data-exit-note]');
exit.addEventListener('click', () => {
  note.textContent = 'Sample only: models/, memory/, agents/, audit-log/ packed into ownwork-bundle.tar.';
});
