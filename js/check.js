// Grown-ups & audio check: progress, clip QA, microphone test, backup, reset.
import { CARDS, PHRASES, DIALOGUES, MINIMAL_PAIRS } from './words.js';
import {
  loadTrackState, saveTrackState, loadPrefs, savePrefs, trackSummary, encodeBackup,
  decodeBackup, defaultState, defaultPrefs,
} from './session.js';
import { initAudio, unlockAudio, playClip, getClipSource, getAudioStatus } from './audio.js';
import { isMicSupported, startRecording, playLastEcho, clearEcho } from './record.js';

const out = document.getElementById('check-app');
const live = document.getElementById('check-status');
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const say = (m) => { live.textContent = m; };
const NAMES = { child: 'Children', adult: 'Adult' };
let prefs = loadPrefs();
const resetArmed = {};

function progressSection() {
  return ['child', 'adult'].map((t) => {
    const s = trackSummary(loadTrackState(t), t);
    const rows = s.units.map((u) => `<tr><th scope="row">${esc(u.titleEn)}</th>
      <td class="tabular">${u.heard}</td><td class="tabular">${u.practiced}</td><td class="tabular">${u.ready}</td><td class="tabular">${u.total}</td></tr>`).join('');
    return `<div><h3>${NAMES[t]}: ${s.ready} of ${s.total} ready</h3>
      <div class="table-wrapper"><table class="qa-table"><caption>Cards by stage (each stage includes the earlier ones)</caption>
      <thead><tr><th scope="col">Unit</th><th scope="col">Heard</th><th scope="col">Practised</th><th scope="col">Ready</th><th scope="col">Total</th></tr></thead>
      <tbody>${rows}</tbody></table></div></div>`;
  }).join('');
}

/** Every other recorded line: Spot the difference words, phrases and conversations. */
const LINES = [
  ...MINIMAL_PAIRS.flatMap((m) => [{ id: m.audioIdA, es: m.a, en: m.aEn }, { id: m.audioIdB, es: m.b, en: m.bEn }]),
  ...PHRASES.map((p) => ({ id: p.audioId, es: p.es, en: p.en })),
  ...DIALOGUES.flatMap((d) => d.turns.flatMap((t) => [
    { id: t.audioId, es: t.promptEs, en: t.promptEn },
    ...t.choices.flatMap((c) => [
      { id: c.audioId, es: c.textEs, en: c.textEn },
      { id: c.replyAudioId, es: c.replyEs, en: c.replyEn },
    ]),
  ])),
].filter((l, i, all) => l.id && l.es && all.findIndex((x) => x.id === l.id) === i);
const CLIP_BY_ID = Object.fromEntries([...CARDS, ...LINES].map((c) => [c.id, c]));
const wrong = new Set();
const wrongText = () => [...wrong].map((id) => `${id}: ${CLIP_BY_ID[id].es}`).join('\n');

function clipTable(caption, clips) {
  const rows = clips.map((c) => `<tr data-clip-id="${c.id}">
    <th scope="row" lang="es">${esc(c.es)}</th><td>${esc(c.en)}</td>
    <td>${getClipSource(c.id) === 'mp3' ? 'Recorded (MP3)' : 'Browser voice'}</td>
    <td><button type="button" class="btn btn-quiet" data-play="${c.id}">Play</button>
    <button type="button" class="btn btn-quiet" data-slow="${c.id}">Slow</button>
    <button type="button" class="btn btn-quiet btn-toggle" data-wrong="${c.id}" aria-pressed="${wrong.has(c.id)}">Sounds wrong</button></td></tr>`).join('');
  return `<div class="table-wrapper"><table class="qa-table"><caption>${caption}</caption>
    <thead><tr><th scope="col">Spanish</th><th scope="col">English</th><th scope="col">Source</th><th scope="col">Check</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

function audioSection() {
  const st = getAudioStatus();
  return `<p>Recorded clips found: <strong class="tabular">${st.mp3Count}</strong>. Browser voice: <strong>${esc(st.selectedVoiceName || 'none found')}</strong> ${esc(st.selectedVoiceLang || '')}.
    Where there is no recorded clip, the browser voice speaks Spain Spanish (es-ES) instead.</p>
    ${clipTable(`All ${CARDS.length} cards`, CARDS)}
    ${clipTable(`Phrases, conversations and similar-sounding words (${LINES.length})`, LINES)}
    <div class="qa-actions"><textarea class="code-textarea" id="wrong-list" rows="3" readonly aria-label="Clips that sound wrong" placeholder="Clips you mark as 'Sounds wrong' appear here to copy.">${esc(wrongText())}</textarea>
    <button type="button" class="btn btn-quiet" data-copy="wrong-list">Copy list</button></div>`;
}

function micSection() {
  if (!isMicSupported()) return '<p>This browser cannot record. That is fine: echo-repeat is optional.</p>';
  return `<div class="mic-panel"><p>Recordings stay on this device and are never saved or uploaded.</p>
    <label class="field-label"><input type="checkbox" id="mic-pref" ${prefs.micEnabled ? 'checked' : ''}> Allow the microphone for “Say it back” in lessons</label>
    <div class="qa-actions"><button type="button" class="btn btn-cobalt" id="mic-btn">Record 3 seconds</button>
    <button type="button" class="btn btn-quiet" id="mic-clear">Delete echo</button></div><p id="mic-msg" class="field-hint"></p></div>`;
}

function backupSection() {
  return `<div class="backup-form"><p>Copy this code somewhere safe to move progress to another device.</p>
    <textarea class="code-textarea" id="backup-out" rows="3" readonly aria-label="Backup code"></textarea>
    <div class="qa-actions"><button type="button" class="btn btn-quiet" id="backup-make">Make backup code</button>
    <button type="button" class="btn btn-quiet" data-copy="backup-out">Copy</button></div>
    <label class="field-label" for="backup-in">Restore from a code</label>
    <textarea class="code-textarea" id="backup-in" rows="3" placeholder="LATTE1...."></textarea>
    <div class="qa-actions"><button type="button" class="btn btn-quiet" id="backup-restore">Restore</button></div>
    <p id="backup-msg" class="field-hint" role="status"></p></div>`;
}

function promptSection() {
  const text = 'You are a patient Spanish tutor from Spain (Castilian, es-ES). Talk with me in short, slow sentences about cafés, greetings and daily life. Use vosotros where natural, pronounce z and c before e or i as a soft th, and after each of my replies give one gentle correction in English, then continue in Spanish.';
  return `<div class="prompt-box"><p lang="en-GB" id="ai-prompt">${esc(text)}</p>
    <button type="button" class="btn btn-quiet" data-copy-text="${esc(text)}">Copy prompt</button></div>`;
}

function resetSection() {
  return `<div class="danger-zone"><p>Resetting clears saved progress for one door on this device. Tap twice to confirm.</p>
    <div class="qa-actions">${['child', 'adult'].map((t) =>
    `<button type="button" class="btn btn-danger" data-reset="${t}">Reset ${NAMES[t]}</button>`).join('')}</div></div>`;
}

function render() {
  out.innerHTML = `
    <section class="check-section"><h2>Progress</h2><div class="check-summary-grid">${progressSection()}</div></section>
    <section class="check-section"><h2>Audio clips</h2>${audioSection()}</section>
    <section class="check-section"><h2>Microphone test</h2>${micSection()}</section>
    <section class="check-section"><h2>Back up or restore</h2>${backupSection()}</section>
    <section class="check-section"><h2>Practise with an AI voice chat</h2>${promptSection()}</section>
    <section class="check-section"><h2>Reset</h2>${resetSection()}</section>
    <section class="check-section"><h2>Offline</h2><p>${'serviceWorker' in navigator && navigator.serviceWorker.controller
    ? 'Offline copy is active.' : 'Offline copy is not active yet. Open the app once on a secure address (https) and it will save itself.'}</p></section>`;
}

out.addEventListener('click', async (e) => {
  const t = e.target.closest('button');
  if (!t) return;
  unlockAudio();
  const c = (id) => CLIP_BY_ID[id];
  if (t.dataset.play) { const card = c(t.dataset.play); playClip(card.id, { text: card.ttsText || card.es }); }
  else if (t.dataset.slow) { const card = c(t.dataset.slow); playClip(card.id, { text: card.ttsText || card.es, slow: true }); }
  else if (t.dataset.wrong) {
    const id = t.dataset.wrong;
    const added = !wrong.delete(id);
    if (added) wrong.add(id);
    t.setAttribute('aria-pressed', String(added));
    document.getElementById('wrong-list').value = wrongText();
    say(added ? 'Added to the list.' : 'Removed from the list.');
  } else if (t.dataset.copy || t.dataset.copyText) {
    const text = t.dataset.copyText || document.getElementById(t.dataset.copy).value;
    try { await navigator.clipboard.writeText(text); say('Copied.'); } catch { say('Copy failed. Select the text and copy it by hand.'); }
  } else if (t.id === 'backup-make') {
    document.getElementById('backup-out').value = encodeBackup(loadTrackState('child'), loadTrackState('adult'), prefs);
  } else if (t.id === 'backup-restore') {
    const msg = document.getElementById('backup-msg');
    const r = decodeBackup(document.getElementById('backup-in').value.trim());
    if (!r.ok) {
      msg.textContent = 'That code is not valid. Copy the whole code, starting with LATTE1. and try again. Your progress has not changed.';
      return;
    }
    saveTrackState(r.child, { replace: true });
    saveTrackState(r.adult, { replace: true });
    prefs = r.prefs; savePrefs(prefs);
    render();
    document.getElementById('backup-msg').textContent = 'Restored.';
  } else if (t.id === 'mic-btn') {
    const msg = document.getElementById('mic-msg');
    msg.textContent = 'Recording...';
    let refused = false;
    startRecording({
      maxMs: 3000,
      onError: () => { refused = true; },
      onStop: (r) => {
        if (refused) msg.textContent = 'The microphone is not available. Allow it in your browser settings and try again.';
        else if (r && r.hasEcho) { msg.textContent = 'Playing it back.'; playLastEcho(); }
        else msg.textContent = 'Nothing was recorded. Try again.';
      },
    });
  } else if (t.id === 'mic-clear') {
    clearEcho(); document.getElementById('mic-msg').textContent = 'Deleted.';
  } else if (t.dataset.reset) {
    const k = t.dataset.reset;
    if (!resetArmed[k]) {
      resetArmed[k] = true; t.textContent = `Tap again to reset ${NAMES[k]}`;
      setTimeout(() => { resetArmed[k] = false; t.textContent = `Reset ${NAMES[k]}`; }, 4000);
    } else {
      saveTrackState(defaultState(k), { replace: true });
      resetArmed[k] = false; say(`${NAMES[k]} progress reset.`); render();
    }
  }
});
out.addEventListener('change', (e) => {
  if (e.target.id === 'mic-pref') {
    prefs = { ...prefs, micEnabled: e.target.checked }; savePrefs(prefs);
  }
});

(async () => { await initAudio(); render(); out.dataset.route = location.hash || '#/'; })();
