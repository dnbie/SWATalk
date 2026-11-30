import { useEffect, useRef, useState } from 'react';

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const speech = window.speechSynthesis;
const errors = {
  'not-allowed': 'Microphone permission was denied. Allow it in browser settings, then retry or type below.',
  'service-not-allowed': 'Speech recognition is blocked by this browser. Try another browser or type below.',
  'audio-capture': 'No microphone was detected. Connect one and retry.',
  'no-speech': 'No clear speech detected. Move somewhere quieter and try again.',
  network: 'Speech recognition lost its network connection. Retry or type below.',
  'language-not-supported': 'This browser does not recognize Tamil speech. You can type your answer below.',
};

export function useVoice(onResult) {
  const [status, setStatus] = useState('idle');
  const [notice, setNotice] = useState('');
  const [interim, setInterim] = useState('');
  const [muted, setMuted] = useState(false);
  const recognizer = useRef(null);
  const utterance = useRef(null);
  const audioState = useRef('idle');
  const listeningTimeout = useRef(null);
  const receive = useRef(onResult);
  receive.current = onResult;

  function activity(value) {
    audioState.current = value;
    setStatus(value);
  }

  function stop() {
    window.clearTimeout(listeningTimeout.current);
    const active = recognizer.current;
    recognizer.current = null;
    active?.abort();
    const talking = utterance.current;
    utterance.current = null;
    if (talking) speech?.cancel();
    setInterim('');
    activity('idle');
  }

  useEffect(() => () => {
    window.clearTimeout(listeningTimeout.current);
    const active = recognizer.current;
    recognizer.current = null;
    active?.abort();
    utterance.current = null;
    speech?.cancel();
  }, []);

  function speak(text) {
    stop();
    if (muted || !text) return;
    const voice = speech?.getVoices().find(item => /^ta(?:[-_]|$)/i.test(item.lang));
    if (!voice) {
      setNotice('Tamil audio is unavailable on this device. Read the transcript or enable a Tamil system voice and replay.');
      return;
    }
    setNotice('');
    const line = new SpeechSynthesisUtterance(text);
    line.voice = voice;
    line.lang = 'ta-IN';
    line.rate = .94;
    utterance.current = line;
    activity('speaking');
    line.onend = () => {
      if (utterance.current === line) {
        utterance.current = null;
        activity('idle');
      }
    };
    line.onerror = () => {
      if (utterance.current !== line) return;
      line.onend();
      setNotice('Tamil audio could not play. Use the transcript or replay the question.');
    };
    speech.speak(line);
  }

  function toggle() {
    if (audioState.current !== 'idle') {
      stop();
      return;
    }
    if (!Recognition) {
      setNotice('This browser does not support speech recognition. Type below or open RAAJI in a compatible browser.');
      return;
    }
    setNotice('');
    const active = new Recognition();
    recognizer.current = active;
    active.lang = 'ta-IN';
    active.interimResults = true;
    active.continuous = false;
    active.maxAlternatives = 1;
    let result;
    let failed = false;
    active.onresult = event => {
      if (recognizer.current !== active) return;
      const last = event.results[event.results.length - 1];
      const { transcript, confidence } = last[0];
      if (last.isFinal) result = { text: transcript.trim(), confidence: Number.isFinite(confidence) ? confidence : null };
      setInterim(transcript);
    };
    active.onerror = event => {
      if (recognizer.current !== active) return;
      failed = true;
      setNotice(errors[event.error] || 'Speech could not be recognized. Tap the mic to retry or type below.');
    };
    active.onend = () => {
      if (recognizer.current !== active) return;
      recognizer.current = null;
      window.clearTimeout(listeningTimeout.current);
      setInterim('');
      activity('idle');
      if (result?.text && !failed) receive.current(result);
      else if (!failed) setNotice('No clear answer was captured. Tap the mic to retry or type below.');
    };
    try {
      active.start();
      activity('listening');
      listeningTimeout.current = window.setTimeout(() => {
        if (recognizer.current !== active) return;
        stop();
        setNotice('Listening timed out. Tap the mic to retry or type below.');
      }, 25000);
    } catch {
      stop();
      setNotice('The microphone could not start. Retry or type below.');
    }
  }

  return { status, notice, interim, muted, toggle, stop, speak,
    toggleMute: () => { stop(); setMuted(value => !value); } };
}
