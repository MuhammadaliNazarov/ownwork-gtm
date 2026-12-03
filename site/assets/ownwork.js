const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const wait = (ms) => new Promise((done) => setTimeout(done, calm ? 0 : ms));
const inView = (nodes, margin, onChange) => {
  const watcher = new IntersectionObserver((entries) => entries.forEach(onChange), { rootMargin: margin });
  nodes.forEach((node) => watcher.observe(node));
};

// Mascot. Frames in robot.webp, left to right: left, front, right, up, blink, happy.
const bot = document.querySelector('.bot');
const bubble = bot.querySelector('.say');
const FRAMES = ['left', 'front', 'right', 'up', 'blink', 'happy'];
let look = 'front';
let flashing = false;
let hush;
const pose = (name) => bot.style.setProperty('--f', FRAMES.indexOf(name));
const speak = (text) => {
  bubble.textContent = text;
  bubble.classList.add('on');
  clearTimeout(hush);
  hush = setTimeout(() => bubble.classList.remove('on'), 5000);
};
const flash = async (name, ms) => {
  if (calm || flashing) return;
  flashing = true;
  pose(name);
  await wait(ms);
  pose(look);
  flashing = false;
};
const cheer = (text) => { speak(text); flash('happy', 1800); };

inView(document.querySelectorAll('[data-say]'), '-45% 0px -45% 0px', (entry) => {
  if (!entry.isIntersecting) return;
  if (entry.target.id === 'top' && innerWidth < 900) bubble.classList.remove('on');  // on a phone it would cover the deed
  else speak(entry.target.dataset.say);
});
if (!calm) {
  addEventListener('pointermove', (event) => {
    if (event.pointerType !== 'mouse') return;
    const box = bot.lastElementChild.getBoundingClientRect();
    const dx = event.clientX - (box.left + box.width / 2);
    const dy = event.clientY - box.top;
    look = dx > 40 ? 'right' : dy < -160 && dx > -260 ? 'up' : dx < -120 ? 'left' : 'front';
    if (!flashing) pose(look);
  }, { passive: true });
  setInterval(() => flash('blink', 140), 3600);
}

// Router log: the six lines in the page type in once, then sample lines stream while it is on screen.
const term = document.querySelector('.term');
const feed = term.querySelector('.feed');
const SAMPLES = [
  ['accounting/close-q3', 'local', 'pii=blocked'], ['marketing/launch-plan', 'claude', 'filtered'],
  ['recruiting/screen-12', 'local', 'trust 0.86'], ['legal/msa-redline', 'claude', 'filtered'],
  ['data/churn-report', 'local', 'trust 0.93'], ['ops/vendor-renewal', 'local', 'pii=blocked'],
];
let next = 0;
let stream;
let onScreen = false;
const pushLine = () => {
  const line = document.createElement('li');
  line.className = 'new';
  SAMPLES[next++ % SAMPLES.length].forEach((text, column) => {
    const cell = document.createElement('span');
    cell.textContent = text;
    if (column === 1) cell.className = text;
    line.append(cell);
  });
  feed.firstElementChild.remove();
  feed.append(line);
};
const startStream = () => {
  term.classList.replace('run', 'done');
  if (!calm && onScreen) stream ??= setInterval(pushLine, 2400);
};
if (calm) term.classList.add('done');
else {
  [...feed.children].forEach((line, index) => line.style.setProperty('--i', index));
  feed.lastElementChild.addEventListener('animationend', startStream, { once: true });
}
inView([term], '0px', (entry) => {
  onScreen = entry.isIntersecting;
  if (calm) return;
  if (!onScreen) { clearInterval(stream); stream = undefined; }
  else if (term.classList.contains('done')) startStream();
  else term.classList.add('run');
});

// Exit button: packs the four deed lines into a sample bundle.
const deed = document.querySelector('.deed');
const exit = deed.querySelector('[data-exit]');
const note = deed.querySelector('[data-exit-note]');
const marks = [...deed.querySelectorAll('li s')];
let packing = false;
exit.addEventListener('click', async () => {
  if (packing) return;
  packing = true;
  deed.classList.remove('packed');
  for (const mark of marks) { mark.textContent = 'EXPORTABLE'; mark.parentElement.classList.remove('out'); }
  deed.style.setProperty('--packed', 0);
  note.textContent = 'Packing a sample bundle…';
  for (const [index, mark] of marks.entries()) {
    await wait(340);
    mark.textContent = 'PACKED';
    mark.parentElement.classList.add('out');
    deed.style.setProperty('--packed', index + 1);
  }
  await wait(340);
  deed.classList.add('packed');
  note.textContent = 'Sample only: models/, memory/, agents/, audit-log/ packed into ownwork-bundle.tar.';
  cheer('That is the whole exit. All of it is yours.');
  packing = false;
});

// Demo form.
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
    cheer('Got it. A person will reply.');
    for (const [key, value] of Object.entries(data)) {  // clear only what was sent, not anything typed since
      if (key !== 'size' && form.elements[key] && form.elements[key].value === value) form.elements[key].value = '';
    }
  } else {
    say(body.error || `Could not record the request (${res.status}). Your details are still in the form.`, 'err');
  }
  sending = false;
});
