// Page plumbing only: buttons, search and timers. The algorithms, drawings and
// explanations all come from the Python package in ../algorithms, run by Pyodide.
{
const $ = (selector, root = document) => root.querySelector(selector);
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const root = document.documentElement.dataset.root;      // from this page to the top of the site
const getJSON = path => fetch(root + path).then(r => { if (!r.ok) throw Error(r.status); return r.json(); });

// Python itself is part of the site, in runtime/. Nothing is fetched from another site.
let python, ready = false, progress = () => {};
const PARTS = { 'pyodide.asm.wasm': ['python-core.json', 'application/wasm'], 'python_stdlib.zip': ['python-library.json', 'application/zip'] };

async function download(names, sizes) {
  const total = names.reduce((sum, n) => sum + sizes[n], 0);
  let got = 0;
  return Promise.all(names.map(async name => {
    const response = await fetch(root + 'runtime/' + name);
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
      tag.src = root + 'runtime/pyodide.js';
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
    try { vm = await loadPyodide({ indexURL: new URL(root + 'runtime/', document.baseURI).href }); }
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

function algorithmPage(page) {
  const typeset = () => window.renderMathInElement?.(page, { throwOnError: false,
    delimiters: [{ left: '$$', right: '$$', display: true }, { left: '$', right: '$', display: false }] });
  new Lab(page).open();
  typeset();
}

function homePage() {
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
      const text = ` ${row.dataset.words} ${row.dataset.words.replace(/[-/(]/g, ' ')}`;   // match the start of a word
      const ok = (!pick.topic || section.dataset.topic === pick.topic) && (!pick.level || row.dataset.level === pick.level)
        && words.every(w => text.includes(' ' + w));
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

// Links from before each algorithm had its own page, such as #dijkstra
const old = document.querySelector(`.list a[href^="${CSS.escape(location.hash.slice(1))}/"]`);
if (location.hash && old) return location.replace(old.href);

const topics = [...document.querySelectorAll('.list section')].map(s => s.dataset.topic);
function route() {
  const topic = topics.includes(location.hash.slice(1)) ? location.hash.slice(1) : '';
  document.querySelectorAll('header nav a').forEach(a => topic && a.hash === '#' + topic ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  if (!topic) return;
  Object.assign(pick, { topic, level: '' }); search.value = ''; filter();
  $('#list').scrollIntoView();
}
addEventListener('hashchange', route);
route();
getJSON('data/dijkstra.json').then(d => {
  demo.steps = d.steps; demo.at = +$('#demo').dataset.at;
  if (!calm) demoRun(true);
}, () => { demoButton.hidden = true; });
}

const page = $('.algo');
if (page) algorithmPage(page);
else if ($('#home')) homePage();
}
