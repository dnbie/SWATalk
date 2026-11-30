import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { spawn } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { createInterface } from 'node:readline';
import { setTimeout as delay } from 'node:timers/promises';
import { test } from 'node:test';
import { JSDOM, VirtualConsole } from 'jsdom';

function connectBackend(onCleanup) {
  const child = spawn(process.env.RAAJI_TEST_PYTHON || '../.venv/bin/python', ['-m', 'tests.stdio_api'], {
    cwd: new URL('../../backend/', import.meta.url),
    stdio: ['pipe', 'pipe', 'inherit'],
  });
  const calls = new Map();
  let id = 0;
  const lines = createInterface({ input: child.stdout });
  lines.on('line', line => {
    const { id, body, status, headers } = JSON.parse(line);
    calls.get(id)?.resolve(new Response(Buffer.from(body, 'base64'), { status, headers }));
    calls.delete(id);
  });
  function disconnected(error) {
    for (const { reject } of calls.values()) reject(error);
    calls.clear();
  }
  child.on('error', disconnected);
  child.stdin.on('error', disconnected);
  child.on('exit', code => disconnected(new Error('Test backend exited with code ' + code)));
  onCleanup(() => { child.stdin.end(); lines.close(); });
  return (path, options = {}) => new Promise((resolve, reject) => {
    calls.set(++id, { resolve, reject });
    child.stdin.write(JSON.stringify({ id, path, method: options.method || 'GET',
      body: options.body && JSON.parse(options.body) }) + '\n');
  });
}

async function eventually(assertion) {
  let failure;
  for (let attempt = 0; attempt < 200; attempt++) {
    try { return assertion(); } catch (error) { failure = error; }
    await delay(20);
  }
  throw failure;
}

test('voice turn, full interview, revision, download and history', { timeout: 25000 }, async t => {
  const request = connectBackend(cleanup => t.after(cleanup));
  const index = await readFile(new URL('../dist/index.html', import.meta.url), 'utf8');
  const entry = /src="([^"]+\.js)"/.exec(index)[1];
  const bundle = await readFile(new URL('../dist' + entry, import.meta.url), 'utf8');
  const pageErrors = [];
  const console = new VirtualConsole();
  console.on('jsdomError', error => pageErrors.push(error));
  console.on('error', error => pageErrors.push(error));
  const { window } = new JSDOM(index, { url:'http://raaji.test', runScripts:'outside-only',
    pretendToBeVisual:true, virtualConsole:console });
  t.after(() => window.close());
  window.fetch = request;
  Object.defineProperty(window, 'crypto', { value: { randomUUID } });
  window.AbortSignal.timeout = AbortSignal.timeout;
  let active = null;
  let utterance = null;
  window.speechSynthesis = {
    getVoices: () => [{ lang:'ta-IN' }],
    speak: line => { assert.equal(active, null); utterance = line; },
    cancel: () => { utterance = null; },
  };
  window.SpeechSynthesisUtterance = class {
    constructor(text) { this.text = text; }
  };
  window.SpeechRecognition = class {
    start() { assert.equal(this.lang, 'ta-IN'); assert.equal(utterance, null); active = this; }
    abort() { active = null; }
  };
  window.eval(bundle);
  const document = window.document;
  const text = () => document.body.textContent;
  const click = label => {
    const button = [...document.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === label || b.textContent.trim() === label);
    assert.ok(button, 'Expected button ' + label);
    button.click();
  };
  const progress = count => eventually(() => assert.equal(document.querySelector('progress')?.value, count));
  function finishSpeaking() {
    const line = utterance;
    utterance = null;
    line?.onend();
  }
  function speech(text, confidence) {
    const recognition = active;
    assert.ok(recognition);
    recognition.onresult({ results: [Object.assign([{ transcript: text, confidence }], { isFinal:true })] });
    active = null;
    recognition.onend();
  }
  async function type(value) {
    await eventually(() => assert.ok(!document.querySelector('input')?.disabled));
    const input = document.querySelector('input');
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    setter.call(input, value);
    input.dispatchEvent(new window.Event('input', { bubbles:true }));
    await eventually(() => assert.equal(document.querySelector('[aria-label="Send answer"]').disabled, false));
    click('Send answer');
  }

  await eventually(() => assert.match(text(), /வணக்கம்! நான் ராஜி/));
  click('Replay prompt');
  await eventually(() => assert.match(text(), /Speaking…/));
  click('Stop speaking');
  await eventually(() => assert.match(text(), /Ready to listen/));
  click('Start listening in Tamil');
  await eventually(() => assert.match(text(), /Listening…/));
  const blocked = active;
  blocked.onerror({ error: 'not-allowed' });
  active = null;
  blocked.onend();
  await eventually(() => assert.match(text(), /Microphone permission was denied/));
  await progress(0);
  click('Start listening in Tamil');
  speech('idea: சிறுதானிய உணவு, location: Coimbatore', .98);
  await progress(2);
  finishSpeaking();
  await eventually(() => assert.match(text(), /Ready to listen/));
  click('Start listening in Tamil');
  speech('ஒரு லட்சம்', .5);
  await eventually(() => assert.match(text(), /100000/));
  await progress(2);
  finishSpeaking();
  await type('ஆம்');
  await progress(3);
  const answers = ['Home cooking', 'Office commuters', 'Tea shops', 'Home kitchen', '45000', '120', '55', '8500',
    '240', '30 regular customers', 'Low risk'];
  for (const [i, answer] of answers.entries()) {
    await type(answer);
    if (i < answers.length - 1) await progress(i + 4);
  }
  await eventually(() => assert.match(text(), /Proceed with a small pilot/));
  assert.match(text(), /₹7,100/);
  assert.match(text(), /30-day validation roadmap/);
  click('Stop audio');
  click('Interview');
  await eventually(() => assert.match(text(), /Ready to listen/));
  click('Start listening in Tamil');
  speech('விலை 150', .97);
  await eventually(() => assert.match(text(), /₹14,300/));
  const url = document.querySelector('a[download]').getAttribute('href');
  const report = await request(url);
  assert.match(report.headers.get('content-disposition'), /^attachment/);
  assert.match(await report.text(), /14300/);
  click('History');
  await eventually(() => assert.match(text(), /சிறுதானிய உணவு/));
  document.querySelector('.history button').click();
  await eventually(() => assert.match(text(), /₹14,300/));
  assert.deepEqual(pageErrors, []);
});
