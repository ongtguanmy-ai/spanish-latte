// Spanish Latte: interactive app (hash router, hub, six modes).
// Calm by design: no coins, streaks, lives or confetti. Never "wrong", only "try again".
import {
  UNITS, UNIT_BY_ID, CARD_BY_ID, PHONICS_IDS, MINIMAL_PAIRS, PATTERN_NOTES,
} from './words.js';
import {
  loadTrackState, saveTrackState, loadPrefs, savePrefs, markHeard, recordAnswer,
  finishVisit, unitProgress, trackSummary, planListenRound, planMatchRound,
  planBuildRound, planDialogueRound, masteryLevel,
} from './session.js';
import { initAudio, unlockAudio, playClip, stopAudio, playSfx } from './audio.js';
import { isMicSupported, startRecording, playLastEcho, stopAll as stopMic } from './record.js';
import { renderArt, loadPicturesManifest, attachArtFallbacks } from './art.js';

const app = document.getElementById('app');
const root = document.body;
const TRACK_LABEL = { child: 'Children', adult: 'Adult' };
const MODE_LABEL = {
  discover: 'Discover', listen: 'Listen & Tap', match: 'Match Pairs',
  build: 'Build the Phrase', dialogue: 'Mini-Dialogue', patterns: 'Patterns',
};

const states = { child: loadTrackState('child'), adult: loadTrackState('adult') };
let prefs = loadPrefs();
let ctx = null; // per-view mutable state
let timers = [];

/* ---------- helpers ---------- */
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const art = (id, opts = {}) => renderArt(id, { decorative: true, ...opts });
const later = (fn, ms) => { timers.push(setTimeout(fn, ms)); };
function clearTimers() { timers.forEach(clearTimeout); timers = []; }
function announce(msg) {
  const el = document.getElementById('app-status');
  if (el) el.textContent = msg;
}
function persist(track) { saveTrackState(states[track]); }
function setPrefs(next) { prefs = next; savePrefs(prefs); }
function sfx(kind) { playSfx(kind, prefs.chimes); }
function say(clipId, text, slow = false) {
  unlockAudio();
  return playClip(clipId, { text, slow });
}
function seedRng() { return Math.random; }

function splitArticle(card) {
  const a = card.article;
  if (a && card.es.toLowerCase().startsWith(`${a.toLowerCase()} `)) {
    return { art: card.es.slice(0, a.length), rest: card.es.slice(a.length + 1) };
  }
  return { art: '', rest: card.es };
}
function genderClass(g) { return g === 'm' ? 'gender-m' : g === 'f' ? 'gender-f' : ''; }
function wordHtml(card) {
  const { art: a, rest } = splitArticle(card);
  const cls = genderClass(card.gender);
  const artHtml = a ? `<span class="article-cue article-cue--${card.gender || 'm'}">${esc(a)}</span> ` : '';
  return `<span lang="es" class="${cls}">${artHtml}${esc(rest)}</span>`;
}
function sylHtml(card) {
  if (!card.syllables || !card.syllables.length) return '';
  const stress = new Set(card.stress || []);
  return card.syllables.map((s, i) =>
    `<span class="syl syl--${i % 6}${stress.has(i) ? ' syl--stressed' : ''}" lang="es">${esc(s)}</span>`
  ).join('<span aria-hidden="true">·</span>');
}
function masteryHtml(card, track) {
  const level = masteryLevel(states[track].cards[card.id]);
  const rank = { new: 0, heard: 1, practiced: 2, ready: 3 }[level];
  const names = ['heard', 'practiced', 'ready'];
  const dots = names.map((n, i) =>
    `<span class="mastery-dot${rank > i ? ` mastery-dot--filled mastery-dot--${n}` : ''}"></span>`).join('');
  const label = { new: 'New', heard: 'Heard', practiced: 'Practised', ready: 'Ready' }[level];
  return `<div class="mastery" aria-label="Mastery: ${label}"><span class="mastery-dots" aria-hidden="true">${dots}</span><span class="mastery-label">${label}</span></div>`;
}
function btn(action, label, cls = 'btn-quiet', extra = '') {
  return `<button type="button" class="btn ${cls}" data-action="${action}" ${extra}>${label}</button>`;
}
const ICON_SPEAKER = '<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" focusable="false"><path d="M3 8v4h3l4 3V5L6 8z" fill="currentColor"/><path d="M13 7.5a3.5 3.5 0 0 1 0 5M15 5a7 7 0 0 1 0 10" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
const ICON_TURTLE = '<span aria-hidden="true">0.75×</span>';

function unitCards(unitId) {
  if (unitId === 'sound') return PHONICS_IDS.map((id) => CARD_BY_ID[id]);
  return UNIT_BY_ID[unitId].cardIds.map((id) => CARD_BY_ID[id]);
}

/* ---------- header ---------- */
function renderHeaderControls(track) {
  const nav = document.querySelector('.header-nav');
  if (!nav) return;
  let box = document.getElementById('header-controls');
  if (!box) {
    box = document.createElement('div');
    box.id = 'header-controls';
    box.style.display = 'contents';
    nav.prepend(box);
  }
  const cur = (t) => (track === t ? 'aria-current="true"' : '');
  box.innerHTML = `
    <div class="door-switch" role="group" aria-label="Choose door">
      <a class="door-option" href="#/child" ${cur('child')}>Children</a>
      <a class="door-option" href="#/adult" ${cur('adult')}>Adult</a>
    </div>
    <button type="button" class="btn btn-quiet btn-toggle" data-action="toggle-chimes" aria-pressed="${prefs.chimes}">Chimes ${prefs.chimes ? 'on' : 'off'}</button>`;
}

/* ---------- router ---------- */
function parseRoute() {
  const parts = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);
  if (!parts.length) return { view: 'landing' };
  const track = parts[0];
  if (track === 'sound') return { view: 'sound', track: prefs.lastDoor || 'child' };
  if (track !== 'child' && track !== 'adult') return { view: 'landing' };
  if (parts.length === 1) return { view: 'hub', track };
  if (parts[1] === 'sound') {
    return parts[2] === 'match'
      ? { view: 'unit', track, unitId: 'sound', mode: 'match' }
      : { view: 'sound', track };
  }
  const unit = UNIT_BY_ID[parts[1]];
  if (!unit || unit.track !== track) return { view: 'hub', track };
  return { view: 'unit', track, unitId: unit.id, mode: parts[2] || 'discover' };
}

function route() {
  clearTimers();
  stopAudio();
  stopMic();
  const r = parseRoute();
  ctx = { route: r };
  const track = r.track || null;
  root.dataset.track = track || '';
  app.dataset.track = track || '';
  if (track && prefs.lastDoor !== track) setPrefs({ ...prefs, lastDoor: track });
  renderHeaderControls(track);
  if (r.view === 'landing') renderLanding();
  else if (r.view === 'hub') renderHub(r.track);
  else if (r.view === 'sound') renderSoundLab(r.track);
  else renderUnit(r);
  attachArtFallbacks(app);
  const h = app.querySelector('h1, h2');
  if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
  window.scrollTo(0, 0);
}

/* ---------- landing ---------- */
function renderLanding() {
  const doors = ['child', 'adult'].map((t) => {
    const s = trackSummary(states[t], t);
    const text = t === 'child'
      ? 'Pictures and sounds first. No reading needed.'
      : 'Same picture-first idea, with spelling, café Spanish and real-life phrases.';
    return `<a class="door-card door-card--${t}" href="#/${t}">
      <div class="door-art">${art(t === 'child' ? 'unit_c3' : 'unit_a1')}</div>
      <h2 class="door-title">${TRACK_LABEL[t]}</h2>
      <p class="door-desc">${text}</p>
      <p class="door-progress tabular">${s.ready} of ${s.total} ready</p>
    </a>`;
  }).join('');
  app.innerHTML = `
    <section class="door-landing">
      <div class="door-art" style="max-inline-size:5.5rem;margin-inline:auto">${art('logo_latte')}</div>
      <h1 class="landing-heading">Spanish Latte</h1>
      <p class="landing-lead">Calm, visual Spain Spanish for children and adults. Pick a door to begin.</p>
      <div class="door-grid">${doors}</div>
    </section>`;
}

/* ---------- hub ---------- */
function renderHub(track) {
  const s = trackSummary(states[track], track);
  const units = UNITS.filter((u) => u.track === track).sort((a, b) => a.order - b.order);
  const cards = units.map((u) => {
    const p = unitProgress(states[track], u.id);
    return `<a class="unit-card${p.pctReady === 100 ? ' unit-card--complete' : ''}" href="#/${track}/${u.id}/discover">
      <div class="unit-art">${art(u.iconId)}</div>
      <div class="unit-body">
        <h3 class="unit-title">${esc(u.titleEn)}</h3>
        <p class="unit-es" lang="es">${esc(u.titleEs)}</p>
        <p class="unit-meta">${esc(u.subtitle)}</p>
      </div>
      <div>
        <div class="progress-bar" role="img" aria-label="${p.ready} of ${p.total} ready"><div class="progress-fill" style="inline-size:${p.pctReady}%"></div></div>
        <p class="unit-meta tabular">${p.ready} of ${p.total} ready</p>
      </div>
    </a>`;
  }).join('');
  app.innerHTML = `
    <section>
      <header class="hub-header">
        <h1>${TRACK_LABEL[track]}</h1>
        <p class="hub-summary tabular">${s.ready} of ${s.total} ready · ${s.practiced} practised · ${s.heard} heard</p>
      </header>
      <div class="unit-grid-wrap"><div class="unit-grid">
        <a class="unit-card" href="#/${track}/sound">
          <div class="unit-art">${art('unit_sound')}</div>
          <div class="unit-body"><h3 class="unit-title">Sound Lab</h3><p class="unit-es" lang="es">Los sonidos</p><p class="unit-meta">Five pure vowels and the tricky letters, with Spain's soft th.</p></div>
          <div><p class="unit-meta">Shared by both doors</p></div>
        </a>
        ${cards}
      </div></div>
    </section>`;
}

/* ---------- unit shell ---------- */
function modesFor(unit) {
  const modes = ['discover', 'listen', 'match'];
  if (planBuildRound(unit.track, unit.id).length) modes.push('build');
  if (unit.dialogueId) modes.push('dialogue');
  if ((unit.patternNoteIds || []).length) modes.push('patterns');
  return modes;
}
function modeBar(track, unitId, modes, current) {
  return `<nav class="mode-bar" aria-label="Modes">${modes.map((m, i) =>
    `<a class="mode-tab" href="#/${track}/${unitId}/${m}" ${m === current ? 'aria-current="page"' : ''}><span class="visually-hidden">Mode ${i + 1}: </span>${MODE_LABEL[m]}</a>`).join('')}</nav>`;
}
function shell(track, unitId, title, modes, current, inner) {
  app.innerHTML = `
    <section>
      <p><a class="nav-link" href="#/${track}">← ${TRACK_LABEL[track]} units</a></p>
      <h1>${esc(title)}</h1>
      ${modeBar(track, unitId, modes, current)}
      <div id="stage" class="stage-wrap">${inner}</div>
      <div id="app-status" class="visually-hidden" role="status" aria-live="polite"></div>
    </section>`;
}
function renderUnit(r) {
  const { track, unitId } = r;
  if (unitId === 'sound') {
    const title = 'Sound Lab: match the sounds';
    shell(track, 'sound', title, [], 'match', '');
    return startMatch(track, 'sound');
  }
  const unit = UNIT_BY_ID[unitId];
  const modes = modesFor(unit);
  const mode = modes.includes(r.mode) ? r.mode : 'discover';
  shell(track, unitId, unit.titleEn, modes, mode, '');
  ({ discover: startDiscover, listen: startListen, match: (t, u) => startMatch(t, u),
    build: startBuild, dialogue: startDialogue, patterns: startPatterns })[mode](track, unitId);
}
const stage = () => document.getElementById('stage');

function completeCard(track, unitId, text) {
  const unit = UNIT_BY_ID[unitId];
  const modes = unit ? modesFor(unit) : [];
  const nextUnit = unit && UNITS.filter((u) => u.track === track).find((u) => u.order === unit.order + 1);
  const next = nextUnit
    ? `<a class="btn btn-sage" href="#/${track}/${nextUnit.id}/discover">Next: ${esc(nextUnit.titleEn)}</a>` : '';
  const other = modes.filter((m) => m !== ctx.route.mode).slice(0, 1)
    .map((m) => `<a class="btn btn-quiet" href="#/${track}/${unitId}/${m}">Try ${MODE_LABEL[m]}</a>`).join('');
  stage().innerHTML = `<div class="complete-card"><h2>${esc(text)}</h2>
    <div class="unit-actions">${other}${next}<a class="btn btn-quiet" href="#/${track}">All units</a></div></div>`;
  sfx('complete');
  announce(text);
}

/* ---------- Discover ---------- */
function startDiscover(track, unitId) {
  ctx.cards = unitCards(unitId);
  ctx.idx = 0;
  drawDiscover(track, unitId);
}
function drawDiscover(track, unitId) {
  const card = ctx.cards[ctx.idx];
  states[track] = markHeard(states[track], card.id);
  persist(track);
  const showEn = prefs.showEnglish[track];
  const syl = prefs.syllables[track];
  const mic = isMicSupported() && prefs.micEnabled;
  stage().innerHTML = `
    <article class="flashcard">
      <div class="flashcard-art">${art(card.artId, { decorative: false, alt: card.en })}</div>
      <div class="flashcard-body">
        <p class="word-es">${wordHtml(card)}</p>
        ${syl ? `<p class="syllables" aria-label="Syllables">${sylHtml(card)}</p>` : ''}
        <p class="phonetic-guide">${esc(card.phonetic)}</p>
        ${showEn ? `<p class="word-en">${esc(card.en)}</p>` : ''}
        ${card.noteEn && track === 'adult' ? `<p class="word-note">${esc(card.noteEn)}</p>` : ''}
        <div class="audio-controls">
          ${btn('hear', `${ICON_SPEAKER} Hear it`, 'btn-primary', `data-id="${card.id}"`)}
          ${btn('hear-slow', `${ICON_TURTLE} Slow`, 'btn-quiet', `data-id="${card.id}"`)}
          ${mic ? btn('echo', 'Say it back', 'btn-cobalt') : ''}
        </div>
        ${masteryHtml(card, track)}
      </div>
    </article>
    <div class="seg-group" style="margin-block-start:var(--space-3)">
      <button type="button" class="seg-item btn-toggle" data-action="toggle-syl" aria-pressed="${syl}">Syllable colours</button>
      <button type="button" class="seg-item btn-toggle" data-action="toggle-en" aria-pressed="${showEn}">English</button>
    </div>
    <div class="stage-nav">
      ${btn('prev', '← Back', 'btn-quiet', ctx.idx === 0 ? 'disabled' : '')}
      <span class="tabular" aria-live="polite">${ctx.idx + 1} of ${ctx.cards.length}</span>
      ${ctx.idx === ctx.cards.length - 1
        ? `<a class="btn btn-sage" href="#/${track}/${unitId}/listen">Now listen &amp; tap →</a>`
        : btn('next', 'Next →', 'btn-sage')}
    </div>`;
  attachArtFallbacks(stage());
  say(card.id, card.ttsText || card.es);
}

/* ---------- Listen & Tap ---------- */
function startListen(track, unitId) {
  ctx.plan = planListenRound(states[track], track, unitId, seedRng());
  ctx.step = 0;
  ctx.misses = 0;
  drawListen(track, unitId);
}
function drawListen(track, unitId) {
  if (ctx.step >= ctx.plan.length) {
    states[track] = finishVisit(states[track], unitId);
    persist(track);
    return completeCard(track, unitId, 'Unit visit done. Well listened.');
  }
  const { cardId, choiceIds } = ctx.plan[ctx.step];
  const target = CARD_BY_ID[cardId];
  ctx.misses = 0;
  const adult = track === 'adult';
  const choices = choiceIds.map((id) => {
    const c = CARD_BY_ID[id];
    return `<button type="button" class="choice-card" data-action="choose" data-id="${id}" aria-label="${adult ? esc(c.es) : `Picture ${esc(c.en)}`}">
      <span class="art-wrap">${art(c.artId)}</span>${adult ? `<span class="word-es" style="font-size:var(--text-body)" lang="es">${esc(c.es)}</span>` : ''}
    </button>`;
  }).join('');
  stage().innerHTML = `
    <div class="listen-prompt">
      <p class="tabular">${ctx.step + 1} of ${ctx.plan.length}</p>
      ${btn('hear', `${ICON_SPEAKER} Listen`, 'btn-primary', `data-id="${cardId}"`)}
      ${btn('hear-slow', `${ICON_TURTLE} Slow`, 'btn-quiet', `data-id="${cardId}"`)}
    </div>
    <div class="choice-grid choice-grid--${choiceIds.length}">${choices}</div>
    <p class="feedback-line" id="fb"></p>`;
  attachArtFallbacks(stage());
  later(() => say(cardId, target.ttsText || target.es), 250);
}
function chooseListen(btnEl) {
  const track = ctx.route.track;
  const { cardId } = ctx.plan[ctx.step];
  const id = btnEl.dataset.id;
  const fb = document.getElementById('fb');
  if (id === cardId) {
    sfx('chime');
    if (ctx.misses === 0) states[track] = recordAnswer(states[track], cardId, true).state;
    persist(track);
    btnEl.classList.add('choice-card--picked');
    stage().querySelectorAll('.choice-card').forEach((b) => { b.disabled = true; });
    const c = CARD_BY_ID[cardId];
    if (fb) fb.innerHTML = `${wordHtml(c)}${track === 'adult' || prefs.showEnglish.child ? ` · ${esc(c.en)}` : ''}`;
    say(cardId, c.ttsText || c.es);
    later(() => { ctx.step += 1; drawListen(track, ctx.route.unitId); }, 1500);
  } else {
    ctx.misses += 1;
    if (ctx.misses === 1) states[track] = recordAnswer(states[track], cardId, false).state;
    persist(track);
    sfx('soft');
    btnEl.classList.add('choice-card--soft-miss');
    btnEl.disabled = true;
    if (fb) fb.textContent = 'Listen once more and try again.';
    later(() => say(cardId, CARD_BY_ID[cardId].ttsText), 300);
    if (ctx.misses >= 2) {
      const right = stage().querySelector(`[data-id="${cardId}"].choice-card`);
      if (right) right.classList.add('choice-card--hint');
    }
  }
}

/* ---------- Match ---------- */
function startMatch(track, unitId) {
  const pairs = planMatchRound(track, unitId, seedRng());
  const shuffled = [...pairs].sort(() => Math.random() - 0.5);
  ctx.pairs = pairs;
  ctx.matched = new Set();
  ctx.pickPic = null;
  ctx.pickWord = null;
  const pics = pairs.map((p) => `<button type="button" class="match-card" data-action="match-pic" data-id="${p.cardId}" aria-label="Picture ${esc(p.en)}">${art(p.artId)}</button>`).join('');
  const words = shuffled.map((p) => {
    const card = CARD_BY_ID[p.cardId];
    const inner = track === 'adult'
      ? `<span class="word-es" style="font-size:var(--text-body)" lang="es">${esc(p.es)}</span>`
      : `${ICON_SPEAKER}`;
    return `<button type="button" class="match-card" data-action="match-word" data-id="${p.cardId}" aria-label="${track === 'adult' ? esc(p.es) : `Sound ${shuffled.indexOf(p) + 1}`}">${inner}</button>`;
  }).join('');
  stage().innerHTML = `
    <p class="listen-prompt">${track === 'adult' ? 'Match each picture to its Spanish.' : 'Tap a picture, then tap the sound that matches.'}</p>
    <div class="match-grid" id="mg-pics">${pics}</div>
    <hr style="border:0;border-block-start:2px dashed var(--border-ui);margin-block:var(--space-4)">
    <div class="match-grid" id="mg-words">${words}</div>
    <p class="feedback-line" id="fb"></p>`;
  attachArtFallbacks(stage());
}
function tryMatch(track, unitId) {
  if (!ctx.pickPic || !ctx.pickWord) return;
  const a = ctx.pickPic.dataset.id;
  const b = ctx.pickWord.dataset.id;
  const els = [ctx.pickPic, ctx.pickWord];
  ctx.pickPic = ctx.pickWord = null;
  if (a === b) {
    sfx('chime');
    ctx.matched.add(a);
    els.forEach((e) => { e.classList.remove('match-card--selected'); e.classList.add('match-card--matched'); e.disabled = true; });
    if (ctx.pairs.length === ctx.matched.size) {
      if (unitId !== 'sound') {
        ctx.pairs.forEach((p) => { states[track] = recordAnswer(states[track], p.cardId, true).state; });
        states[track] = finishVisit(states[track], unitId);
        persist(track);
      }
      later(() => completeCard(track, unitId, 'All matched. Lovely and calm.'), 900);
    }
  } else {
    sfx('soft');
    els.forEach((e) => { e.classList.remove('match-card--selected'); e.classList.add('match-card--soft-miss'); });
    later(() => els.forEach((e) => e.classList.remove('match-card--soft-miss')), 700);
    const fb = document.getElementById('fb');
    if (fb) fb.textContent = 'Not that pair. Have another go.';
  }
}

/* ---------- Build the Phrase ---------- */
function startBuild(track, unitId) {
  ctx.plan = planBuildRound(track, unitId, seedRng());
  ctx.step = 0;
  drawBuild(track, unitId);
}
function drawBuild(track, unitId) {
  if (ctx.step >= ctx.plan.length) {
    states[track] = finishVisit(states[track], unitId);
    persist(track);
    return completeCard(track, unitId, 'Phrases built. Nicely said.');
  }
  const p = ctx.plan[ctx.step];
  ctx.tray = [];
  ctx.done = false;
  paintBuild(track, unitId);
}
function paintBuild(track, unitId) {
  const p = ctx.plan[ctx.step];
  const tile = (t, action) => `<button type="button" class="lego-block lego-block--${t.role}" data-action="${action}" data-id="${t.id}" lang="es">${esc(t.text)}</button>`;
  const bank = p.tiles.filter((t) => !ctx.tray.includes(t.id)).map((t) => tile(t, 'tile-add')).join('');
  const tray = ctx.tray.map((id) => tile(p.tiles.find((t) => t.id === id), 'tile-remove')).join('');
  stage().innerHTML = `
    <p class="build-prompt">${esc(p.en)}</p>
    <p class="tabular">${ctx.step + 1} of ${ctx.plan.length}</p>
    <div class="build-tray" aria-label="Your phrase">${tray || '<span class="field-hint">Tap the blocks in order.</span>'}</div>
    <div class="build-bank" aria-label="Blocks">${bank}</div>
    <div class="build-actions">
      ${btn('hear-phrase', `${ICON_SPEAKER} Hear it`, 'btn-primary')}
      ${btn('undo', 'Undo', 'btn-quiet', ctx.tray.length && !ctx.done ? '' : 'disabled')}
      ${ctx.done ? btn('build-next', 'Next →', 'btn-sage') : ''}
    </div>
    <p class="feedback-line" id="fb">${ctx.done ? `<span lang="es">${esc(p.es)}</span>` : ''}</p>`;
}
function addTile(track, unitId, id) {
  const p = ctx.plan[ctx.step];
  ctx.tray.push(id);
  paintBuild(track, unitId);
  if (ctx.tray.length === p.answerIds.length) {
    const ok = p.answerIds.every((x, i) => ctx.tray[i] === x);
    const fb = document.getElementById('fb');
    if (ok) {
      ctx.done = true;
      sfx('chime');
      paintBuild(track, unitId);
      say(p.audioId, p.es);
    } else {
      sfx('soft');
      if (fb) fb.textContent = 'Nearly. Listen to the phrase and rearrange the blocks.';
      say(p.audioId, p.es);
    }
  }
}

/* ---------- Mini-Dialogue ---------- */
function startDialogue(track, unitId) {
  const unit = UNIT_BY_ID[unitId];
  ctx.dlg = planDialogueRound(unit.dialogueId);
  ctx.turn = 0;
  ctx.log = [];
  ctx.hintShown = false;
  stage().innerHTML = `
    <div class="dialogue-scene">${art(ctx.dlg.sceneArtId, { decorative: false, alt: ctx.dlg.titleEn })}</div>
    <h2>${esc(ctx.dlg.titleEn)} <span lang="es" class="unit-es">${esc(ctx.dlg.titleEs)}</span></h2>
    <div class="dialogue-log" id="dlg-log" aria-live="polite"></div>
    <div class="dialogue-choices" id="dlg-choices"></div>
    <p class="feedback-line" id="fb"></p>`;
  attachArtFallbacks(stage());
  showTurn(track);
}
function bubble(kind, speaker, es, en) {
  const showEn = prefs.showEnglish[ctx.route.track];
  return `<div class="bubble bubble--${kind}"><span class="bubble-speaker">${esc(speaker)}</span><p class="bubble-es" lang="es">${esc(es)}</p>${showEn && en ? `<p class="bubble-en">${esc(en)}</p>` : ''}</div>`;
}
function showTurn(track) {
  const turn = ctx.dlg.turns[ctx.turn];
  const log = document.getElementById('dlg-log');
  log.insertAdjacentHTML('beforeend', bubble('partner', turn.speakerName, turn.promptEs, turn.promptEn));
  say(turn.audioId, turn.promptEs);
  document.getElementById('fb').textContent = '';
  document.getElementById('dlg-choices').innerHTML = turn.choices.map((c) =>
    `<button type="button" class="btn btn-quiet" data-action="dlg-choose" data-id="${c.id}" lang="es">${esc(c.textEs)}</button>`).join('');
}
function chooseDialogue(el) {
  const track = ctx.route.track;
  const turn = ctx.dlg.turns[ctx.turn];
  const c = turn.choices.find((x) => x.id === el.dataset.id);
  const fb = document.getElementById('fb');
  say(c.audioId, c.textEs);
  if (!c.correct) {
    sfx('soft');
    el.disabled = true;
    el.classList.add('choice-card--soft-miss');
    fb.textContent = c.hintEn || 'Try another answer.';
    return;
  }
  sfx('chime');
  const log = document.getElementById('dlg-log');
  log.insertAdjacentHTML('beforeend', bubble('learner', 'You', c.textEs, c.textEn));
  document.getElementById('dlg-choices').innerHTML = '';
  const last = ctx.turn === ctx.dlg.turns.length - 1;
  if (!last) {
    ctx.turn += 1;
    later(() => showTurn(track), 1400);
  } else {
    later(() => {
      if (c.replyEs) {
        log.insertAdjacentHTML('beforeend', bubble('partner', turn.speakerName, c.replyEs, c.replyEn));
        say(c.replyAudioId, c.replyEs);
      }
      states[track] = finishVisit(states[track], ctx.route.unitId);
      persist(track);
      later(() => completeCard(track, ctx.route.unitId, 'Conversation finished. Muy bien.'), 2600);
    }, 1400);
  }
}

/* ---------- Patterns ---------- */
function startPatterns(track, unitId) {
  const unit = UNIT_BY_ID[unitId];
  const notes = unit.patternNoteIds.map((id) => PATTERN_NOTES.find((n) => n.id === id)).filter(Boolean);
  const ex = (e) => `<p class="pattern-pair"><span class="pattern-es" lang="es">${esc(e.es)}</span> <span class="pattern-en">${esc(e.en)}</span></p>`;
  stage().innerHTML = `<div class="pattern-grid">${notes.map((n) => `
    <section class="pattern-card"><h2>${esc(n.titleEn)}</h2><p>${esc(n.summaryEn)}</p>
    ${(n.examples || []).map(ex).join('')}
    ${(n.tileGroups || []).map((g) => `<p><strong>${esc(g.label)}</strong></p><div class="verb-grid">${g.endings.map((e) =>
      `<span class="verb-tile"><span class="pattern-en">${esc(e.tag)}</span> <span lang="es">${esc(e.full)}</span></span>`).join('')}</div>`).join('')}
    ${n.tipEn ? `<p class="word-note">${esc(n.tipEn)}</p>` : ''}</section>`).join('')}</div>`;
}

/* ---------- Sound Lab ---------- */
function renderSoundLab(track) {
  const cards = PHONICS_IDS.map((id) => CARD_BY_ID[id]);
  const tiles = cards.map((c) => {
    const vowel = c.id.length === 4 && 'aeiou'.includes(c.id[3]);
    return `<button type="button" class="phonics-tile phonics-tile--${vowel ? 'vowel' : 'tricky'}" data-action="phon" data-id="${c.id}" aria-pressed="false">
      <span class="phonics-glyph" lang="es">${esc(c.es)}</span></button>`;
  }).join('');
  const pairs = MINIMAL_PAIRS.map((m) => `
    <div class="minimal-pair"><button type="button" class="btn btn-quiet" data-action="hear-raw" data-id="${m.audioIdA}" data-text="${esc(m.a)}"><span class="pair-side" lang="es">${esc(m.a)}</span></button>
    <button type="button" class="btn btn-quiet" data-action="hear-raw" data-id="${m.audioIdB}" data-text="${esc(m.b)}"><span class="pair-side" lang="es">${esc(m.b)}</span></button>
    <p class="field-hint">${esc(m.aEn)} vs ${esc(m.bEn)}. ${esc(m.hintEn)}</p></div>`).join('');
  app.innerHTML = `
    <section>
      <p><a class="nav-link" href="#/${track}">← ${TRACK_LABEL[track]} units</a></p>
      <h1>Sound Lab</h1>
      <p class="field-hint">Tap a letter to hear it. Spanish vowels are always short and pure. In Spain, z and c before e or i is a soft th.</p>
      <div class="phonics-grid">${tiles}</div>
      <article class="flashcard" id="phon-detail" style="margin-block-start:var(--space-4)" hidden></article>
      <h2>Spot the difference</h2>${pairs}
      <p><a class="btn btn-sage" href="#/${track}/sound/match">Match the sounds →</a></p>
      <div id="app-status" class="visually-hidden" role="status" aria-live="polite"></div>
    </section>`;
}
function showPhonic(el) {
  const track = ctx.route.track;
  const c = CARD_BY_ID[el.dataset.id];
  states[track] = markHeard(states[track], c.id);
  persist(track);
  app.querySelectorAll('.phonics-tile').forEach((t) => t.setAttribute('aria-pressed', String(t === el)));
  const d = document.getElementById('phon-detail');
  d.hidden = false;
  d.innerHTML = `<div class="flashcard-art">${art(c.artId, { decorative: false, alt: c.en })}</div>
    <div class="flashcard-body"><p class="word-es" lang="es">${esc(c.es)}</p><p class="phonetic-guide">${esc(c.phonetic)}</p>
    <p class="word-note">${esc(c.noteEn || '')}</p>
    <div class="audio-controls">${btn('hear', `${ICON_SPEAKER} Hear it`, 'btn-primary', `data-id="${c.id}"`)}${btn('hear-slow', `${ICON_TURTLE} Slow`, 'btn-quiet', `data-id="${c.id}"`)}</div></div>`;
  attachArtFallbacks(d);
  say(c.id, c.ttsText || c.es);
}

/* ---------- events ---------- */
let micHandle = null;
app.addEventListener('click', (e) => {
  const el = e.target.closest('[data-action]');
  if (!el || el.disabled) return;
  const a = el.dataset.action;
  const track = ctx.route && ctx.route.track;
  const unitId = ctx.route && ctx.route.unitId;
  unlockAudio();
  const card = el.dataset.id ? CARD_BY_ID[el.dataset.id] : null;
  switch (a) {
    case 'hear': say(el.dataset.id, card && (card.ttsText || card.es)); break;
    case 'hear-slow': say(el.dataset.id, card && (card.ttsText || card.es), true); break;
    case 'hear-raw': say(el.dataset.id, el.dataset.text); break;
    case 'hear-phrase': { const p = ctx.plan[ctx.step]; say(p.audioId, p.es); break; }
    case 'prev': ctx.idx -= 1; drawDiscover(track, unitId); break;
    case 'next': ctx.idx += 1; drawDiscover(track, unitId); break;
    case 'toggle-syl': setPrefs({ ...prefs, syllables: { ...prefs.syllables, [track]: !prefs.syllables[track] } }); drawDiscover(track, unitId); break;
    case 'toggle-en': setPrefs({ ...prefs, showEnglish: { ...prefs.showEnglish, [track]: !prefs.showEnglish[track] } }); drawDiscover(track, unitId); break;
    case 'echo':
      if (micHandle) { micHandle.stop(); micHandle = null; el.textContent = 'Say it back'; break; }
      el.textContent = 'Stop';
      micHandle = startRecording({ onStop: () => { micHandle = null; el.textContent = 'Say it back'; playLastEcho(); } });
      break;
    case 'choose': chooseListen(el); break;
    case 'match-pic':
      if (ctx.pickPic) ctx.pickPic.classList.remove('match-card--selected');
      ctx.pickPic = el; el.classList.add('match-card--selected'); sfx('tick');
      say(el.dataset.id, card.ttsText || card.es); tryMatch(track, unitId); break;
    case 'match-word':
      if (ctx.pickWord) ctx.pickWord.classList.remove('match-card--selected');
      ctx.pickWord = el; el.classList.add('match-card--selected'); sfx('tick');
      say(el.dataset.id, card.ttsText || card.es); tryMatch(track, unitId); break;
    case 'tile-add': sfx('pop'); addTile(track, unitId, el.dataset.id); break;
    case 'tile-remove': if (!ctx.done) { ctx.tray = ctx.tray.filter((x) => x !== el.dataset.id); paintBuild(track, unitId); } break;
    case 'undo': ctx.tray.pop(); paintBuild(track, unitId); break;
    case 'build-next': ctx.step += 1; drawBuild(track, unitId); break;
    case 'dlg-choose': chooseDialogue(el); break;
    case 'phon': showPhonic(el); break;
    default: break;
  }
});
document.querySelector('.site-header').addEventListener('click', (e) => {
  if (e.target.closest('[data-action="toggle-chimes"]')) {
    setPrefs({ ...prefs, chimes: !prefs.chimes });
    renderHeaderControls(ctx.route && ctx.route.track);
  }
});
document.addEventListener('keydown', (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey) return;
  const tag = (e.target.tagName || '').toLowerCase();
  if (tag === 'input' || tag === 'textarea') return;
  const mode = ctx && ctx.route && ctx.route.mode;
  if (mode === 'discover' && ctx.cards) {
    if (e.key === 'ArrowRight' && ctx.idx < ctx.cards.length - 1) { ctx.idx += 1; drawDiscover(ctx.route.track, ctx.route.unitId); }
    else if (e.key === 'ArrowLeft' && ctx.idx > 0) { ctx.idx -= 1; drawDiscover(ctx.route.track, ctx.route.unitId); }
  }
  if (e.key.toLowerCase() === 's' && ctx.cards && mode === 'discover') {
    const c = ctx.cards[ctx.idx]; say(c.id, c.ttsText || c.es, true);
  }
  if (/^[1-4]$/.test(e.key) && mode === 'listen') {
    const b = stage().querySelectorAll('.choice-card:not(:disabled)')[0] && stage().querySelectorAll('.choice-card')[Number(e.key) - 1];
    if (b && !b.disabled) b.click();
  }
});

window.addEventListener('hashchange', route);
document.addEventListener('visibilitychange', () => { if (document.hidden) { stopAudio(); stopMic(); } });

(async function boot() {
  initAudio();
  await loadPicturesManifest();
  route();
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
}());
