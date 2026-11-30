import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { AudioLines, ChartNoAxesCombined, ChevronRight, CircleHelp, Clock3, Menu, MessageSquare, Mic, Plus, Send, Sparkles, Volume2, VolumeX, X } from 'lucide-react';
import { api } from './api';
import { Report } from './report';
import { useVoice } from './voice';
import './style.css';

const greeting = 'வணக்கம்! நான் ராஜி. நீங்கள் தொடங்க விரும்பும் தொழிலைப் பற்றி சொல்லுங்கள். அது உங்களுக்கு சரியான தொழிலா என்பதை நாம் ஆராயலாம்.';
const initial = { messages: [{ role: 'assistant', text: greeting }], step: 0, total: 14, active_label: 'Business idea' };
const sectionNames = ['Interview', 'Assessment', 'History'];

function BrandMark({ size = 22 }) {
  return <div className="brand-mark"><AudioLines size={size}/></div>;
}

function App() {
  const [state, setState] = useState(initial);
  const [mode, setMode] = useState('demo');
  const [section, setSection] = useState('Interview');
  const [history, setHistory] = useState([]);
  const [menu, setMenu] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [draft, setDraft] = useState('');
  const [edit, setEdit] = useState(null);
  const [failed, setFailed] = useState(null);
  const [help, setHelp] = useState(false);
  const [historyError, setHistoryError] = useState('');
  const [historyLoading, setHistoryLoading] = useState(true);
  const transcript = useRef(null);
  const locked = useRef(false);
  const voice = useVoice(send);

  async function refresh() {
    setHistoryLoading(true);
    setHistoryError('');
    try { setHistory(await api('/assessments')); }
    catch { setHistoryError('Could not load previous assessments.'); }
    finally { setHistoryLoading(false); }
  }

  useEffect(() => {
    api('/health').then(data => setMode(data.mode)).catch(() => {});
    refresh();
  }, []);

  useEffect(() => {
    if (transcript.current) transcript.current.scrollTop = transcript.current.scrollHeight;
  }, [state.messages, voice.interim, section]);

  function select(value) {
    if (value !== section) voice.stop();
    setSection(value);
    setMenu(false);
  }

  async function run(action) {
    if (locked.current) return;
    locked.current = true;
    setBusy(true);
    setError('');
    try { await action(); }
    catch (err) { setError(err.status ? err.message : 'The connection was interrupted. Check that the server is running and try again.'); }
    finally { locked.current = false; setBusy(false); }
  }

  async function send(input) {
    const text = input.text.trim();
    if (!text) return;
    const payload = { request_id: input.request_id || globalThis.crypto?.randomUUID?.(), text, confidence: input.confidence ?? null, revision: Boolean(state.complete),
      field: state.pending && Object.keys(state.pending).length ? null : edit?.key };
    voice.stop();
    setFailed(payload);
    await run(async () => {
      let active = state;
      if (!active.id) {
        active = await api('/assessments', { method:'POST', body:{} });
        setState(active);
      }
      let result;
      try {
        result = await api('/assessments/' + active.id + '/turn', { method:'POST', body:{ ...payload, revision: Boolean(active.complete && !Object.keys(active.pending).length), version:active.version } });
      } catch (err) {
        if (err.status !== 409) throw err;
        setState(await api('/assessments/' + active.id));
        throw err;
      }
      setState(result);
      setDraft('');
      setFailed(null);
      const assessmentUpdated = result.complete && result.report && !Object.keys(result.pending).length &&
        (result.step !== active.step || JSON.stringify(result.numbers) !== JSON.stringify(active.numbers));
      if (assessmentUpdated) {
        setEdit(null);
        setSection('Assessment');
      }
      voice.speak(assessmentUpdated ? result.report.spoken : result.messages.at(-1).text);
      refresh();
    });
  }

  function open(id) {
    voice.stop();
    run(async () => {
      const saved = await api('/assessments/' + id);
      setState(saved);
      setEdit(null);
      setDraft('');
      setFailed(null);
      select(saved.complete ? 'Assessment' : 'Interview');
    });
  }

  function start(sample) {
    voice.stop();
    run(async () => {
      const result = await api('/assessments', { method:'POST', body:{ sample } });
      setState(result);
      setEdit(null);
      setDraft('');
      setFailed(null);
      select(sample ? 'Assessment' : 'Interview');
      if (!sample) voice.speak(greeting);
      refresh();
    });
  }

  function revise(key, label) {
    setEdit({key, label});
    select('Interview');
  }

  const activeLabel = edit?.label || state.active_label || 'Financial revisions';
  const status = busy ? 'thinking' : voice.status;
  const statusCopy = { idle: 'Ready to listen', listening: 'Listening…', thinking: 'Thinking…', speaking: 'Speaking…' };
  const navIcons = [MessageSquare, ChartNoAxesCombined, Clock3];

  return <div className="app-shell">
    <header className="mobile-bar"><div className="brand"><BrandMark/><strong>RAAJI <em>AI</em></strong></div><button className="icon-button" aria-label={menu ? 'Close navigation' : 'Open navigation'} aria-expanded={menu} onClick={() => setMenu(!menu)}>{menu ? <X/> : <Menu/>}</button></header>
    <aside className={menu ? 'sidebar sidebar-open' : 'sidebar'}>
      <div className="brand"><BrandMark/><div><strong>RAAJI <em>AI</em></strong><small>VALIDATE BEFORE YOU INVEST</small></div></div>
      <button className="primary new" disabled={busy} onClick={() => start()}><Plus size={19}/> New assessment</button>
      <nav aria-label="Workspace"><span className="nav-label">WORKSPACE</span>{sectionNames.map((name, i) => {
        const Icon = navIcons[i];
        return <button key={name} aria-current={section === name ? 'page' : undefined} className={section === name ? 'nav-active' : ''} onClick={() => select(name)}><Icon size={18}/>{name}{section === name && <ChevronRight size={15} className="nav-arrow"/>}</button>;
      })}</nav>
      <div className="examples"><span className="nav-label">SAMPLE SCENARIOS</span><button disabled={busy} onClick={() => start('snacks')}><Sparkles size={16}/> Millet snack boxes</button><button disabled={busy} onClick={() => start('tailoring')}><Sparkles size={16}/> Tailoring & alterations</button></div>
      <div className="side-bottom"><button onClick={() => setHelp(!help)} aria-expanded={help}><CircleHelp size={18}/> Voice help</button>{help && <p>Tap the mic after RAAJI finishes speaking. Speak Tamil or mixed Tamil-English. Tap again to stop. If audio fails, type an answer.</p>}</div>
    </aside>
    <main>
      <div className="topline"><div>Workspace <ChevronRight size={15}/> <strong>{section}</strong></div><span className="mode"><span/>{state.sample ? 'Sample scenario' : mode === 'demo' ? 'Demo mode' : 'Live AI mode'}</span></div>
      <div className="content">
        <header className="page-heading">
          <div className="eyebrow"><Sparkles size={16}/> {section === 'Interview' ? 'TAMIL VOICE ASSISTANT' : section === 'Assessment' ? 'BUSINESS INTELLIGENCE' : 'YOUR WORKSPACE'}</div>
          <h1>{section === 'Interview' ? 'Validate before you invest.' : section === 'Assessment' ? 'Business assessment' : 'Previous assessments'}</h1>
          <p>{section === 'Interview' ? 'Talk through your idea in Tamil. RAAJI will help you test the numbers and decide what to do next.' : section === 'Assessment' ? (state.answers?.idea || 'Your recommendation, financial scenarios and next steps.') : 'Reopen an interview or review a saved assessment.'}</p>
        </header>
        {error && <div className="alert" role="alert">{error} {failed && <button disabled={busy} onClick={() => send(failed)}>Retry answer</button>}</div>}
        {section === 'Interview' && <>
          <div className="workspace">
            <section className="panel voice-panel" aria-label="Voice controls">
              <div className="voice-top"><span><Mic size={16}/> Voice interview</span><button className="icon-button" aria-label={voice.muted ? 'Unmute Tamil audio' : 'Mute Tamil audio'} onClick={voice.toggleMute}>{voice.muted ? <VolumeX size={19}/> : <Volume2 size={19}/>}</button></div>
              <div className="orb-zone">
                <div className="orb-rings"><div/><div/><div/></div>
                <button className={'mic ' + status} disabled={busy} aria-label={status === 'listening' ? 'Stop listening' : status === 'speaking' ? 'Stop speaking' : 'Start listening in Tamil'} onClick={voice.toggle}><Mic size={42} strokeWidth={1.65}/></button>
                <div className="wave" aria-hidden="true">{[11,18,29,17,34,23,12,22,30,15,10].map((height,i) => <i key={i} style={{ height, animationDelay: i * 65 + 'ms' }} className={status === 'listening' || status === 'speaking' ? 'active-wave' : ''}/>)}</div>
              </div>
              <div className="voice-copy"><h2 aria-live="polite">{statusCopy[status]}</h2><p>{status === 'idle' ? 'Tap the microphone and speak in Tamil' : status === 'listening' ? 'Speak clearly. Pause when you finish.' : status === 'thinking' ? 'RAAJI is processing your answer.' : 'The microphone is off during playback.'}</p></div>
              <div className="voice-footer"><span><span className="dot"/> தமிழ் <span className="language-code">· ta-IN</span></span><button className="text-button" disabled={busy || voice.muted} onClick={() => voice.speak(state.messages.filter(m => m.role === 'assistant').at(-1)?.text)}><Volume2 size={15}/> Replay prompt</button></div>
            </section>
            <section className="panel conversation" aria-label="Conversation">
              <header><div className="conversation-icon"><MessageSquare size={20}/></div><div><h2>Conversation</h2><p>Live transcript</p></div></header>
              <div className="transcript" ref={transcript} role="log" aria-live="polite">{state.messages.map((item, i) => <div className={'message ' + item.role} key={i}>{item.role === 'assistant' && <BrandMark size={15}/>}<div><span>{item.role === 'assistant' ? 'RAAJI' : 'You'}</span><p lang={item.role === 'assistant' ? 'ta' : undefined}>{item.text}</p></div></div>)}{voice.interim && <div className="message user"><div><span>Listening</span><p>{voice.interim}</p></div></div>}</div>
              <div className="composer">{voice.notice && <p className="notice" role="status">{voice.notice}</p>}{edit && <p className="notice">Revising {edit.label}. Say or type the new value.</p>}
              <form onSubmit={event => { event.preventDefault(); send({text:draft}); }}><input aria-label="Type your answer" placeholder={state.complete && !edit ? 'Try “price 120” to revise an assumption…' : 'Type an answer instead…'} maxLength={1500} value={draft} disabled={busy} onChange={event => setDraft(event.target.value)}/><button aria-label="Send answer" disabled={busy || !draft.trim()}><Send size={18}/></button></form></div>
            </section>
          </div>
          <section className="panel progress-card"><div className="progress-title"><div className="conversation-icon"><ChartNoAxesCombined size={20}/></div><div><h2>Interview progress</h2><p>{state.complete && !edit ? 'Interview complete' : activeLabel}</p></div><strong>{state.step} / {state.total}</strong></div><progress aria-label="Interview progress" value={state.step} max={state.total}/></section>
        </>}
        {section === 'Assessment' && <>
          {voice.notice && <p className="notice" role="status">{voice.notice}</p>}
          <Report state={state} revise={revise} play={() => voice.speak(state.report?.spoken)} speaking={voice.status === 'speaking'} stop={voice.stop} muted={voice.muted}/>
        </>}
        {section === 'History' && <section className="panel history">{historyLoading ? <p>Loading assessments…</p> : historyError ? <p role="alert">{historyError} <button className="secondary" onClick={refresh}>Retry</button></p> : history.length ? history.map(item => <button key={item.id} disabled={busy} onClick={() => open(item.id)}><div className="conversation-icon"><Clock3 size={19}/></div><span><strong>{item.idea}</strong><small>{new Date(item.updated).toLocaleDateString()} · {item.complete ? 'Complete' : 'In progress'}{item.sample ? ' · Sample' : ''}</small></span><ChevronRight size={18}/></button>) : <p>Assessments are saved here when you begin an interview or open a sample.</p>}</section>}
      </div>
    </main>
  </div>;
}

createRoot(document.getElementById('root')).render(<App/>);
