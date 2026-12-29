// Spanish Latte audio runtime (browser ES module, safe to import in Node).
// Single AudioContext, relative audio/manifest.json, pitch-preserved slow mode,
// instant synth micro-SFX, and Castilian (es-ES) Web Speech fallback.

const MANIFEST_URL = './audio/manifest.json';
const SPEECH_CASCADE = ['es-ES', 'es-MX', 'es-419', 'es-US', 'es'];
const MAX_PLAYBACK_TIMEOUT_MS = 8000;
const VOICES_WAIT_MS = 400;
const SLOW_MP3_RATE = 0.75;
const SLOW_SPEECH_RATE = 0.72;
const NORMAL_SPEECH_RATE = 0.95;

// Tiny 0.1s silent PCM WAV used as iOS mute-switch bypass when playback starts.
const SILENT_WAV_DATA_URI =
  'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA';

let audioCtx = null;
let silentLoopEl = null;
let manifestLoaded = false;
let manifestClips = Object.create(null);
const failedClipIds = new Set();
const arrayBufferCache = new Map();
const audioBufferCache = new Map();
const objectUrlCache = new Map();

let playbackToken = 0;
let activeCleanup = null;
let activeUtterance = null;
let visibilityBound = false;
let selectedVoice = null;
let selectedVoiceName = null;
let selectedVoiceLang = null;

function isValidRelativeAssetPath(value) {
  if (typeof value !== 'string') return false;
  const trimmed = value.trim();
  if (!trimmed || trimmed.startsWith('/')) return false;
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) return false;
  if (trimmed.includes('\\')) return false;
  const segments = trimmed.split('/');
  if (segments.some((seg) => seg === '..' || seg === '')) return false;
  return true;
}

function normalizeTag(tag) {
  return String(tag ?? '')
    .trim()
    .replace(/_/g, '-')
    .toLowerCase();
}

function getSpeechSynthesis() {
  const synth = globalThis.speechSynthesis ?? globalThis.window?.speechSynthesis ?? null;
  if (!synth || typeof synth.speak !== 'function') return null;
  return synth;
}

function getUtteranceCtor() {
  return (
    globalThis.SpeechSynthesisUtterance ??
    globalThis.window?.SpeechSynthesisUtterance ??
    null
  );
}

function getAudioContextCtor() {
  return (
    globalThis.AudioContext ??
    globalThis.webkitAudioContext ??
    globalThis.window?.AudioContext ??
    globalThis.window?.webkitAudioContext ??
    null
  );
}

function getAudioElCtor() {
  return globalThis.Audio ?? globalThis.window?.Audio ?? null;
}

function pickBestSpanishVoice(voices) {
  if (!Array.isArray(voices) || voices.length === 0) return null;

  for (const preferred of SPEECH_CASCADE) {
    const target = normalizeTag(preferred);
    const exact = voices.find((v) => v && normalizeTag(v.lang) === target);
    if (exact) return exact;

    const regional = voices.find(
      (v) => v && normalizeTag(v.lang).startsWith(`${target}-`)
    );
    if (regional) return regional;
  }
  return null;
}

function refreshSelectedVoice(synth = getSpeechSynthesis()) {
  if (!synth || typeof synth.getVoices !== 'function') {
    selectedVoice = null;
    selectedVoiceName = null;
    selectedVoiceLang = null;
    return null;
  }
  try {
    const voices = synth.getVoices();
    const chosen = pickBestSpanishVoice(voices);
    selectedVoice = chosen;
    selectedVoiceName = chosen?.name ?? null;
    selectedVoiceLang = chosen?.lang ?? null;
    return chosen;
  } catch {
    return null;
  }
}

function ensureAudioContext() {
  if (audioCtx && audioCtx.state !== 'closed') return audioCtx;
  const Ctor = getAudioContextCtor();
  if (!Ctor) return null;
  try {
    audioCtx = new Ctor();
    return audioCtx;
  } catch {
    audioCtx = null;
    return null;
  }
}

function applyPlaybackAudioSession() {
  try {
    const nav = globalThis.navigator;
    if (nav && nav.audioSession && 'type' in nav.audioSession) {
      nav.audioSession.type = 'playback';
    }
  } catch {
    // Ignore unsupported audioSession restrictions.
  }
}

function startSilentWavBypass() {
  if (silentLoopEl) return;
  const AudioCtor = getAudioElCtor();
  if (!AudioCtor) return;
  try {
    const el = new AudioCtor(SILENT_WAV_DATA_URI);
    el.loop = true;
    el.volume = 0;
    el.setAttribute?.('playsinline', '');
    const maybePromise = el.play?.();
    if (maybePromise && typeof maybePromise.catch === 'function') {
      maybePromise.catch(() => {});
    }
    silentLoopEl = el;
  } catch {
    // Ignore data URI or autoplay errors in headless/restricted browsers.
  }
}

function handleVisibilityChange() {
  const doc = globalThis.document;
  if (!doc) return;
  if (doc.visibilityState === 'hidden') {
    stopAudio();
    return;
  }
  if (doc.visibilityState === 'visible') {
    if (audioCtx && (audioCtx.state === 'suspended' || audioCtx.state === 'interrupted')) {
      try {
        const res = audioCtx.resume?.();
        if (res && typeof res.catch === 'function') res.catch(() => {});
      } catch {
        // Ignore resume failure until next gesture.
      }
    }
    refreshSelectedVoice();
  }
}

function bindVisibilityListener() {
  if (visibilityBound) return;
  const doc = globalThis.document;
  if (!doc || typeof doc.addEventListener !== 'function') return;
  doc.addEventListener('visibilitychange', handleVisibilityChange);
  visibilityBound = true;
}

function parseManifest(data) {
  const next = Object.create(null);
  if (!data || typeof data !== 'object' || !data.clips || typeof data.clips !== 'object') {
    return next;
  }
  for (const clipId of Object.keys(data.clips)) {
    const item = data.clips[clipId];
    if (!item || typeof item !== 'object') continue;
    if (!isValidRelativeAssetPath(item.audioUrl)) continue;
    const slowUrl = isValidRelativeAssetPath(item.slowUrl) ? item.slowUrl.trim() : null;
    next[clipId] = {
      audioUrl: item.audioUrl.trim(),
      slowUrl,
      text: typeof item.text === 'string' ? item.text.normalize('NFC') : '',
      voice: typeof item.voice === 'string' ? item.voice : null,
    };
  }
  return next;
}

/**
 * Loads relative ./audio/manifest.json gracefully (never throws on 404/malformed JSON)
 * and wires visibilitychange recovery.
 */
export async function initAudio(opts = {}) {
  bindVisibilityListener();
  refreshSelectedVoice();

  // Reset manifest lookup state on fresh init calls.
  manifestLoaded = false;
  manifestClips = Object.create(null);
  failedClipIds.clear();
  if (opts.clearCache) {
    arrayBufferCache.clear();
    audioBufferCache.clear();
    for (const url of objectUrlCache.values()) {
      try {
        globalThis.URL?.revokeObjectURL?.(url);
      } catch {
        // Ignore revoke error.
      }
    }
    objectUrlCache.clear();
  }

  const fetchFn = globalThis.fetch;
  if (typeof fetchFn !== 'function') {
    return getAudioStatus();
  }

  try {
    const res = await fetchFn(opts.manifestUrl || MANIFEST_URL);
    if (!res || !res.ok) {
      return getAudioStatus();
    }
    const text = await res.text();
    if (!text || !text.trim()) {
      return getAudioStatus();
    }
    const data = JSON.parse(text);
    manifestClips = parseManifest(data);
    manifestLoaded = true;
  } catch {
    manifestLoaded = false;
    manifestClips = Object.create(null);
  }

  return getAudioStatus();
}

/**
 * Creates/resumes the single AudioContext, sets playback audio session,
 * and starts silent looping WAV mute-switch bypass safely.
 */
export function unlockAudio() {
  bindVisibilityListener();
  applyPlaybackAudioSession();
  const ctx = ensureAudioContext();
  if (ctx && (ctx.state === 'suspended' || ctx.state === 'interrupted')) {
    try {
      const res = ctx.resume?.();
      if (res && typeof res.catch === 'function') res.catch(() => {});
    } catch {
      // Ignore autoplay errors until user gesture.
    }
  }
  startSilentWavBypass();
  refreshSelectedVoice();
  return Boolean(ctx);
}

/**
 * Stops any active MP3 or Web Speech playback immediately.
 */
export function stopAudio() {
  playbackToken += 1;
  if (activeCleanup) {
    const cleanup = activeCleanup;
    activeCleanup = null;
    try {
      cleanup();
    } catch {
      // Ignore cleanup errors.
    }
  }
  activeUtterance = null;
  const synth = getSpeechSynthesis();
  if (synth && typeof synth.cancel === 'function') {
    try {
      synth.cancel();
    } catch {
      // Ignore cancel errors.
    }
  }
}

function getPreferredLang(requestedLang, chosenVoice) {
  if (chosenVoice?.lang) return chosenVoice.lang;
  const norm = normalizeTag(requestedLang);
  if (!norm || norm === 'es') return 'es-ES';
  return requestedLang;
}

function waitForVoices(synth, token) {
  const existing = refreshSelectedVoice(synth);
  if (existing) return Promise.resolve(existing);

  let initialList = [];
  try {
    initialList = synth.getVoices?.() ?? [];
  } catch {
    return Promise.resolve(null);
  }
  if (initialList.length > 0) return Promise.resolve(null);
  if (typeof synth.addEventListener !== 'function') return Promise.resolve(null);

  return new Promise((resolve) => {
    let settled = false;
    let timer = null;

    const finish = () => {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      try {
        synth.removeEventListener?.('voiceschanged', onVoicesChanged);
      } catch {
        // Ignore removal error.
      }
      if (token !== playbackToken) {
        resolve(null);
        return;
      }
      resolve(refreshSelectedVoice(synth));
    };

    const onVoicesChanged = () => finish();
    synth.addEventListener('voiceschanged', onVoicesChanged);
    timer = setTimeout(finish, VOICES_WAIT_MS);
  });
}

function setPreservesPitch(el) {
  try {
    if ('preservesPitch' in el) el.preservesPitch = true;
    if ('mozPreservesPitch' in el) el.mozPreservesPitch = true;
    if ('webkitPreservesPitch' in el) el.webkitPreservesPitch = true;
  } catch {
    // Ignore read-only properties in mock elements.
  }
}

async function fetchClipBytes(url) {
  if (arrayBufferCache.has(url)) {
    return arrayBufferCache.get(url);
  }
  const fetchFn = globalThis.fetch;
  if (typeof fetchFn !== 'function') {
    throw new Error('fetch unavailable');
  }
  const res = await fetchFn(url);
  if (!res || !res.ok) {
    throw new Error(`HTTP ${res?.status ?? 'error'}`);
  }
  const buf = await res.arrayBuffer();
  if (!buf || buf.byteLength === 0) {
    throw new Error('Empty audio payload');
  }
  arrayBufferCache.set(url, buf);
  return buf;
}

function getOrCreateObjectUrl(url, bytes) {
  if (objectUrlCache.has(url)) return objectUrlCache.get(url);
  if (typeof globalThis.Blob !== 'function' || typeof globalThis.URL?.createObjectURL !== 'function') {
    return url;
  }
  const blobUrl = globalThis.URL.createObjectURL(new globalThis.Blob([bytes], { type: 'audio/mpeg' }));
  objectUrlCache.set(url, blobUrl);
  return blobUrl;
}

function playWithHtmlAudio(url, rate, token, timeoutMs, onStart, finish) {
  const AudioCtor = getAudioElCtor();
  if (!AudioCtor) return Promise.resolve(false);

  return new Promise((resolve) => {
    let started = false;
    let settled = false;
    let timer = null;
    let el = null;

    const cleanup = () => {
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
      if (el) {
        el.onplay = null;
        el.onended = null;
        el.onerror = null;
        try {
          el.pause?.();
          el.currentTime = 0;
        } catch {
          // Ignore pause errors.
        }
        el = null;
      }
    };

    const settle = (ok, notifyEnd) => {
      if (settled) return;
      settled = true;
      cleanup();
      if (activeCleanup === cleanup) activeCleanup = null;
      if (notifyEnd) finish();
      resolve(ok);
    };

    try {
      el = new AudioCtor(url);
      setPreservesPitch(el);
      el.playbackRate = rate;
      el.preload = 'auto';
      el.setAttribute?.('playsinline', '');
    } catch {
      settle(false, false);
      return;
    }

    const cleanupWrapper = () => settle(true, true);
    activeCleanup = cleanupWrapper;

    const finishWithClear = (ok, notifyEnd) => {
      if (activeCleanup === cleanupWrapper) activeCleanup = null;
      settle(ok, notifyEnd);
    };

    el.onplay = () => {
      if (settled || token !== playbackToken) return;
      if (!started) {
        started = true;
        onStart?.('mp3');
      }
    };

    el.onended = () => {
      if (token !== playbackToken) {
        finishWithClear(true, false);
        return;
      }
      finishWithClear(true, true);
    };

    el.onerror = () => {
      finishWithClear(started, started);
    };

    timer = setTimeout(() => {
      finishWithClear(true, true);
    }, timeoutMs);

    try {
      const playResult = el.play?.();
      if (playResult && typeof playResult.then === 'function') {
        playResult
          .then(() => {
            if (!settled && !started && token === playbackToken) {
              started = true;
              onStart?.('mp3');
            }
          })
          .catch(() => {
            finishWithClear(false, false);
          });
      } else if (!started && token === playbackToken) {
        started = true;
        onStart?.('mp3');
      }
    } catch {
      finishWithClear(false, false);
    }
  });
}

async function playWithWebAudioBuffer(url, bytes, rate, token, timeoutMs, onStart, finish) {
  const ctx = ensureAudioContext();
  if (!ctx || typeof ctx.decodeAudioData !== 'function' || typeof ctx.createBufferSource !== 'function') {
    return false;
  }

  let decoded = audioBufferCache.get(url);
  if (!decoded) {
    // Copy bytes because decodeAudioData detaches the passed ArrayBuffer.
    decoded = await ctx.decodeAudioData(bytes.slice(0));
    audioBufferCache.set(url, decoded);
  }
  if (token !== playbackToken) return true;

  if (ctx.state === 'suspended' || ctx.state === 'interrupted') {
    try {
      await ctx.resume?.();
    } catch {
      return false;
    }
  }
  if (token !== playbackToken) return true;

  return new Promise((resolve) => {
    let settled = false;
    let source = null;
    let timer = null;

    const cleanup = () => {
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
      if (source) {
        source.onended = null;
        try {
          source.stop?.();
          source.disconnect?.();
        } catch {
          // Ignore stop/disconnect on ended node.
        }
        source = null;
      }
    };

    const settle = (notifyEnd) => {
      if (settled) return;
      settled = true;
      cleanup();
      if (activeCleanup === cleanup) activeCleanup = null;
      if (notifyEnd) finish();
      resolve(true);
    };

    try {
      source = ctx.createBufferSource();
      source.buffer = decoded;
      if (source.playbackRate && typeof source.playbackRate === 'object') {
        source.playbackRate.value = rate;
      } else {
        source.playbackRate = rate;
      }
      source.connect(ctx.destination);
      const cleanupWrapper = () => settle(true);
      activeCleanup = cleanupWrapper;
      source.onended = () => {
        if (activeCleanup === cleanupWrapper) activeCleanup = null;
        settle(token === playbackToken);
      };
      timer = setTimeout(() => {
        if (activeCleanup === cleanupWrapper) activeCleanup = null;
        settle(true);
      }, timeoutMs);
      onStart?.('mp3');
      source.start(0);
    } catch {
      cleanup();
      resolve(false);
    }
  });
}

async function runSpeechFallback(text, requestedLang, slow, token, timeoutMs, onStart, finish) {
  const synth = getSpeechSynthesis();
  const UtteranceCtor = getUtteranceCtor();
  if (!synth || !UtteranceCtor || !text) {
    finish();
    return;
  }

  const chosenVoice = await waitForVoices(synth, token);
  if (token !== playbackToken) {
    finish();
    return;
  }

  try {
    synth.cancel?.();
  } catch {
    // Ignore cancel errors.
  }

  await new Promise((resolve) => {
    let settled = false;
    let started = false;
    let timer = null;
    let cleanupWrapper = null;

    const cleanup = () => {
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
      activeUtterance = null;
    };

    const settle = () => {
      if (settled) return;
      settled = true;
      cleanup();
      if (cleanupWrapper && activeCleanup === cleanupWrapper) activeCleanup = null;
      finish();
      resolve();
    };

    let utterance;
    try {
      utterance = new UtteranceCtor(text.normalize('NFC'));
    } catch {
      settle();
      return;
    }

    utterance.lang = getPreferredLang(requestedLang, chosenVoice);
    if (chosenVoice) {
      utterance.voice = chosenVoice;
    }
    utterance.rate = slow ? SLOW_SPEECH_RATE : NORMAL_SPEECH_RATE;

    activeUtterance = utterance;
    cleanupWrapper = () => {
      try {
        synth.cancel?.();
      } catch {
        // Ignore cancel errors.
      }
      settle();
    };
    activeCleanup = cleanupWrapper;

    utterance.onstart = () => {
      if (settled || token !== playbackToken) return;
      if (!started) {
        started = true;
        onStart?.('speech');
      }
    };
    utterance.onend = () => settle();
    utterance.onerror = () => settle();

    timer = setTimeout(() => {
      try {
        synth.cancel?.();
      } catch {
        // Ignore cancel errors.
      }
      settle();
    }, timeoutMs);

    try {
      synth.speak(utterance);
    } catch {
      settle();
    }
  });
}

/**
 * Returns 'mp3' when a valid manifest clip exists and has not failed, else 'speech'.
 */
export function getClipSource(clipId) {
  if (
    typeof clipId === 'string' &&
    !failedClipIds.has(clipId) &&
    Object.hasOwn(manifestClips, clipId)
  ) {
    return 'mp3';
  }
  return 'speech';
}

/**
 * Plays a clip by ID from audio/manifest.json with pitch-preserved slow mode,
 * falling back seamlessly to es-ES-first Web Speech if missing or failed.
 * Always resolves cleanly within <= 8000ms.
 */
export function playClip(clipId, opts = {}) {
  stopAudio();
  const token = playbackToken;
  const slow = opts.slow === true;
  const timeoutMs = Math.min(
    MAX_PLAYBACK_TIMEOUT_MS,
    Math.max(100, Number(opts.timeoutMs) || MAX_PLAYBACK_TIMEOUT_MS)
  );
  const clip =
    typeof clipId === 'string' && Object.hasOwn(manifestClips, clipId) && !failedClipIds.has(clipId)
      ? manifestClips[clipId]
      : null;
  const fallbackText = String(opts.text ?? clip?.text ?? '').normalize('NFC');
  const requestedLang = opts.lang || 'es';
  const synth = getSpeechSynthesis();
  const UtteranceCtor = getUtteranceCtor();

  let source = 'none';
  if (clip) {
    source = 'mp3';
  } else if (synth && UtteranceCtor && fallbackText) {
    source = 'speech';
  }

  let ended = false;
  let resolveDone;
  const done = new Promise((resolve) => {
    resolveDone = resolve;
  });

  const finish = () => {
    if (ended) return;
    ended = true;
    try {
      opts.onEnd?.();
    } catch {
      // Never break runtime state on caller callback errors.
    }
    resolveDone();
  };

  const stop = () => {
    if (token === playbackToken) {
      stopAudio();
    }
    finish();
  };

  const run = async () => {
    if (clip) {
      const usedSlowUrl = Boolean(slow && clip.slowUrl);
      const targetUrl = usedSlowUrl ? clip.slowUrl : clip.audioUrl;
      const rate = slow && !usedSlowUrl ? SLOW_MP3_RATE : 1.0;

      let played = false;
      try {
        const bytes = await fetchClipBytes(targetUrl);
        if (token !== playbackToken) {
          finish();
          return;
        }

        // Prefer HTMLAudioElement for pitch-preserved slow playback when no pre-baked slowUrl exists.
        if (slow && !usedSlowUrl && getAudioElCtor()) {
          const mediaUrl = getOrCreateObjectUrl(targetUrl, bytes);
          played = await playWithHtmlAudio(
            mediaUrl,
            rate,
            token,
            timeoutMs,
            opts.onStart,
            finish
          );
          if (!played && token === playbackToken) {
            played = await playWithWebAudioBuffer(
              targetUrl,
              bytes,
              rate,
              token,
              timeoutMs,
              opts.onStart,
              finish
            );
          }
        } else {
          played = await playWithWebAudioBuffer(
            targetUrl,
            bytes,
            rate,
            token,
            timeoutMs,
            opts.onStart,
            finish
          );
          if (!played && token === playbackToken && getAudioElCtor()) {
            const mediaUrl = getOrCreateObjectUrl(targetUrl, bytes);
            played = await playWithHtmlAudio(
              mediaUrl,
              rate,
              token,
              timeoutMs,
              opts.onStart,
              finish
            );
          }
        }
      } catch {
        played = false;
      }

      if (played) {
        if (!ended) finish();
        return;
      }
      if (token !== playbackToken) {
        finish();
        return;
      }

      failedClipIds.add(clipId);
      try {
        opts.onFallback?.('mp3_failed');
      } catch {
        // Ignore callback error.
      }
    } else if (source === 'speech') {
      try {
        opts.onFallback?.('no_mp3');
      } catch {
        // Ignore callback error.
      }
    }

    if (token !== playbackToken) {
      finish();
      return;
    }

    if (synth && UtteranceCtor && fallbackText) {
      await runSpeechFallback(
        fallbackText,
        requestedLang,
        slow,
        token,
        timeoutMs,
        opts.onStart,
        finish
      );
    } else {
      finish();
    }
  };

  run().catch(() => finish());

  return { source, stop, done };
}

function scheduleTone(ctx, { freqStart, freqEnd = freqStart, delay = 0, duration = 0.08, gain = 0.06 }) {
  if (typeof ctx.createOscillator !== 'function' || typeof ctx.createGain !== 'function') {
    return;
  }
  const now = Number(ctx.currentTime) || 0;
  const start = now + delay;
  const end = start + duration;

  const osc = ctx.createOscillator();
  const amp = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(freqStart, start);
  if (freqEnd !== freqStart && typeof osc.frequency.exponentialRampToValueAtTime === 'function') {
    osc.frequency.exponentialRampToValueAtTime(freqEnd, end);
  }

  amp.gain.setValueAtTime(0.0001, start);
  if (typeof amp.gain.linearRampToValueAtTime === 'function') {
    amp.gain.linearRampToValueAtTime(gain, start + Math.min(0.015, duration * 0.3));
  }
  if (typeof amp.gain.exponentialRampToValueAtTime === 'function') {
    amp.gain.exponentialRampToValueAtTime(0.0001, end);
  }

  osc.connect(amp);
  amp.connect(ctx.destination);
  osc.start(start);
  osc.stop(end + 0.01);
}

/**
 * Plays calm synthesized oscillator micro-SFX.
 * Strictly no oscillator or AudioContext is created when `enabled` is false.
 */
export function playSfx(kind, enabled = true) {
  if (!enabled) return false;
  const ctx = ensureAudioContext();
  if (!ctx) return false;

  if (ctx.state === 'suspended' || ctx.state === 'interrupted') {
    try {
      const res = ctx.resume?.();
      if (res && typeof res.catch === 'function') res.catch(() => {});
    } catch {
      // Ignore resume error.
    }
  }

  try {
    switch (kind) {
      case 'tick':
        scheduleTone(ctx, { freqStart: 520, freqEnd: 380, duration: 0.045, gain: 0.05 });
        return true;
      case 'pop':
        scheduleTone(ctx, { freqStart: 340, freqEnd: 540, duration: 0.08, gain: 0.07 });
        return true;
      case 'chime':
        scheduleTone(ctx, { freqStart: 523.25, duration: 0.16, gain: 0.06 });
        scheduleTone(ctx, { freqStart: 659.25, delay: 0.08, duration: 0.22, gain: 0.06 });
        return true;
      case 'soft':
        scheduleTone(ctx, { freqStart: 270, freqEnd: 220, duration: 0.13, gain: 0.045 });
        return true;
      case 'complete':
        scheduleTone(ctx, { freqStart: 523.25, duration: 0.16, gain: 0.06 });
        scheduleTone(ctx, { freqStart: 659.25, delay: 0.1, duration: 0.16, gain: 0.06 });
        scheduleTone(ctx, { freqStart: 783.99, delay: 0.2, duration: 0.3, gain: 0.065 });
        return true;
      default:
        return false;
    }
  } catch {
    return false;
  }
}

/**
 * Returns audio subsystem status for the check.html QA inspector.
 */
export function getAudioStatus() {
  const synth = getSpeechSynthesis();
  refreshSelectedVoice(synth);
  const mp3Count = Object.keys(manifestClips).filter((id) => !failedClipIds.has(id)).length;
  return {
    manifestLoaded,
    mp3Count,
    speechAvailable: Boolean(synth && getUtteranceCtor()),
    selectedVoiceName,
    selectedVoiceLang,
  };
}
