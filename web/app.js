// Page plumbing only: routing, buttons and timers. The algorithms, drawings and
// explanations all come from the Python package in ../algorithms, run by Pyodide.
{
const $ = (selector, root = document) => root.querySelector(selector);
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const getJSON = path => fetch(path).then(r => { if (!r.ok) throw Error(r.status); return r.json(); });

// Python itself is part of the site, in runtime/. Nothing is fetched from another site.
let python, ready = false, progress = () => {};
const PARTS = { 'pyodide.asm.wasm': ['python-core.json', 'application/wasm'], 'python_stdlib.zip': ['python-library.json', 'application/zip'] };

async function download(names, sizes) {
  const total = names.reduce((sum, n) => sum + sizes[n], 0);
  let got = 0;
  return Promise.all(names.map(async name => {
    const response = await fetch('runtime/' + name);
    if (!response.ok) throw Error(name + ' ' + response.status);
    const reader = response.body.getReader(), pieces = [];
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      pieces.push(value); got += value.length;
      progress(Math.min(99, Math.round(100 * got / total)));
    }
    const text = JSON.parse(await new Blob(pieces).text());
    const packed = Uint8Array.from(atob(text), c => c.charCodeAt(0));
    return new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  }));
}

function startPython() {
  python ??= (async () => {
    const files = await getJSON('data/engine.json');
    const names = Object.values(PARTS).map(p => p[0]);
    const bytes = await download(names, files.sizes);
    await new Promise((ok, fail) => {
      const tag = document.createElement('script');
      tag.src = 'runtime/pyodide.js';
      tag.onload = ok; tag.onerror = () => fail(Error('pyodide.js'));
      document.head.append(tag);
    });
    // Pyodide asks for its two large files by name. Hand it the ones we have just unpacked.
    const realFetch = window.fetch;
    window.fetch = (url, options) => {
      const name = String(url.url ?? url).split('/').pop(), part = PARTS[name];
      return part ? Promise.resolve(new Response(bytes[names.indexOf(part[0])], { headers: { 'Content-Type': part[1] } })) : realFetch(url, options);
    };
    let vm;
    try { vm = await loadPyodide({ indexURL: new URL('runtime/', document.baseURI).href }); }
    finally { window.fetch = realFetch; }
    vm.FS.mkdirTree('/app/algorithms');
    for (const [name, code] of Object.entries(files.code)) vm.FS.writeFile('/app/algorithms/' + name, code);
    vm.runPython('import sys; sys.path.insert(0, "/app"); from algorithms import run_json');
    ready = true;
    return vm.globals.get('run_json');
  })();
  python.catch(() => { python = undefined; });
  return python;
}

class Lab {
  constructor(page) {
    this.page = page; this.id = page.id.slice(2);
    this.steps = []; this.at = 0; this.request = 0; this.seed = 0;
    this.q = s => $(s, page);
    this.lines = [...page.querySelectorAll('.code pre span')];
    this.inputs = [...page.querySelectorAll('[data-param]')];
    this.q('.play').onclick = () => this.timer ? this.stop() : this.play();
    this.q('.next').onclick = () => { this.stop(); this.show(this.at + 1); };
    this.q('.prev').onclick = () => { this.stop(); this.show(this.at - 1); };
    this.q('.time').oninput = e => { this.stop(); this.show(+e.target.value); };
    const fresh = this.q('.new');
    if (fresh) fresh.onclick = () => { this.seed = 1 + Math.floor(Math.random() * 1e6); this.run(); };
    for (const input of this.inputs) {
      input.oninput = () => this.labels();
      input.onchange = () => this.run();
    }
    this.labels();
  }
  labels() {
    for (const i of this.inputs) if (i.type === 'range') i.parentNode.querySelector('output').textContent = i.value;
  }
  note(text, bad) { const n = this.q('.lab .note'); n.textContent = text; n.classList.toggle('bad', !!bad); }
  async open() {
    if (this.steps.length) return;
    try {
      const data = await getJSON(`data/${this.id}.json`);
      if (!this.steps.length) { this.seed ||= data.seed; this.load(data.steps); }
    } catch { this.note('The example did not load. Try refreshing the page.', true); }
    this.note('This is a ready-made example. Change the input to run your own.');
  }
  async run() {
    const mine = ++this.request;
    this.stop(); this.note(ready ? 'Computing...' : 'Loading Python, only this once...');
    progress = p => { if (mine === this.request) this.note(`Loading Python, only this once... ${p}%`); };
    try {
      const engine = await startPython();
      if (mine !== this.request) return;
      const params = Object.fromEntries(this.inputs.map(i => [i.dataset.param, i.value]));
      const result = JSON.parse(engine(this.id, JSON.stringify(params), this.seed));
      if (result.error) return this.note(result.error, true);
      this.load(result.steps);
      this.note(`Python computed ${result.steps.length} steps.`);
    } catch (error) {
      console.error(error);
      if (mine === this.request) this.note('Python did not load, so the picture has not changed. Check your connection and try again.', true);
    }
  }
  load(steps) { this.steps = steps; this.q('.time').max = steps.length - 1; this.show(0); }
  show(n) {
    if (!this.steps.length) return;
    this.at = Math.max(0, Math.min(this.steps.length - 1, n));
    const step = this.steps[this.at];
    this.q('.pic').innerHTML = step.svg;              // built and escaped by our own Python code
    this.q('.say').textContent = step.text;
    this.lines.forEach((line, i) => line.classList.toggle('on', i === step.line));
    this.q('.state').replaceChildren(...step.state.map(([key, value]) => {
      const row = document.createElement('span'), k = document.createElement('b');
      k.textContent = key + ' '; row.append(k, value); return row;
    }));
    this.q('.time').value = this.at;
    this.q('.count').textContent = `Step ${this.at + 1} of ${this.steps.length}`;
    this.q('.prev').disabled = !this.at;
    this.q('.next').disabled = this.at === this.steps.length - 1;
  }
  play() {
    if (this.at === this.steps.length - 1) this.show(0);
    const tick = () => {
      this.show(this.at + 1);
      if (this.at === this.steps.length - 1) return this.stop();
      this.timer = setTimeout(tick, this.delay());
    };
    this.timer = setTimeout(tick, this.delay());
    this.q('.play').textContent = 'Pause';
  }
  delay() { return 4000 * Math.pow(.68, this.q('.pace').value - 1); }   // 4 s down to about 0.12 s
  stop() { clearTimeout(this.timer); this.timer = 0; this.q('.play').textContent = 'Play'; }
}

const labs = {};
for (const page of document.querySelectorAll('.algo')) labs[page.id.slice(2)] = new Lab(page);

// home page animation
const demo = { steps: [], at: 0, timer: 0 };
const demoButton = $('#demo-toggle');
function demoStep() {
  const s = demo.steps[demo.at = (demo.at + 1) % demo.steps.length];
  $('#demo').innerHTML = s.svg; $('#demo-text').textContent = s.text;
}
function demoRun(on) {
  clearInterval(demo.timer); demo.timer = on && demo.steps.length ? setInterval(demoStep, 2600) : 0;
  demoButton.textContent = demo.timer ? 'Pause' : 'Play';
}
demoButton.onclick = () => demoRun(!demo.timer);

// search and filters
const pick = { topic: '', level: '' };
const search = $('#search');
function filter() {
  const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
  let shown = 0;
  for (const section of document.querySelectorAll('.list section')) {
    let here = 0;
    for (const row of section.querySelectorAll('a')) {
      const ok = (!pick.topic || section.dataset.topic === pick.topic) && (!pick.level || row.dataset.level === pick.level)
        && words.every(w => row.dataset.words.includes(w));
      row.hidden = !ok; here += ok;
    }
    section.hidden = !here; shown += here;
  }
  $('#none').hidden = shown > 0;
  for (const kind of ['topic', 'level'])
    for (const chip of document.querySelectorAll(`.chips [data-${kind}]`)) chip.setAttribute('aria-pressed', chip.dataset[kind] === pick[kind]);
}
search.oninput = filter;
for (const kind of ['topic', 'level'])
  for (const chip of document.querySelectorAll(`.chips [data-${kind}]`)) chip.onclick = () => { pick[kind] = chip.dataset[kind]; filter(); };

// Typeset a page only when it is opened: all twenty at once would be slow on a phone.
const typeset = new Set();
function math(page) {
  if (typeset.has(page) || !window.renderMathInElement) return;
  typeset.add(page);
  renderMathInElement(page, { throwOnError: false,
    delimiters: [{ left: '$$', right: '$$', display: true }, { left: '$', right: '$', display: false }] });
}

const topics = [...document.querySelectorAll('.list section')].map(s => s.dataset.topic);
function route(first) {
  const id = location.hash.slice(1), lab = labs[id], topic = topics.includes(id) ? id : '';
  $('#home').hidden = !!lab;
  for (const [key, other] of Object.entries(labs)) { other.page.hidden = key !== id; if (key !== id) other.stop(); }
  document.querySelectorAll('header nav a').forEach(a => a.hash === '#' + id ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  document.title = lab ? $('h1', lab.page).textContent + ' | AIgorithmsHub' : 'AIgorithmsHub';
  if (lab) { demoRun(false); lab.open(); math(lab.page); }
  else {
    if (topic || id === 'home') { pick.topic = topic; pick.level = ''; search.value = ''; filter(); }
    if (!demo.steps.length) getJSON('data/dijkstra.json').then(d => {
      demo.steps = d.steps; demo.at = +$('#demo').dataset.at;
      if (!calm && !labs[location.hash.slice(1)]) demoRun(true);
    }, () => { demoButton.hidden = true; });
  }
  if (topic) $('#list').scrollIntoView();
  else if (first !== true) scrollTo(0, 0);
}
addEventListener('hashchange', route);
route(true);
}
