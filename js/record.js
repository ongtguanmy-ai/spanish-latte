// Spanish Latte local-only echo-repeat microphone helper (browser ES module, Node-safe).
// Echo audio lives exclusively in memory as an ArrayBuffer.
// NEVER uploaded, fetched, or persisted to localStorage/sessionStorage/IndexedDB.

const MAX_RECORD_MS = 8000;

let activeStream = null;
let activeRecorder = null;
let activeMaxTimer = null;
let activeVisibilityHandler = null;
let activeRecordToken = 0;

let lastEchoBuffer = null;
let lastEchoMime = 'audio/webm';
let activeEchoCleanup = null;
let activeEchoObjectUrl = null;
let echoAudioCtx = null;

function setAudioSessionType(type) {
  try {
    const nav = globalThis.navigator;
    if (nav && nav.audioSession && 'type' in nav.audioSession) {
      nav.audioSession.type = type;
    }
  } catch {
    // Ignore unsupported audioSession restrictions.
  }
}

function stopStreamTracks(stream) {
  if (!stream || typeof stream.getTracks !== 'function') return;
  for (const track of stream.getTracks()) {
    try {
      track.stop?.();
    } catch {
      // Ignore track stop errors.
    }
  }
}

function revokeEchoObjectUrl() {
  if (!activeEchoObjectUrl) return;
  try {
    globalThis.URL?.revokeObjectURL?.(activeEchoObjectUrl);
  } catch {
    // Ignore revoke errors.
  }
  activeEchoObjectUrl = null;
}

function clearActiveTimersAndListeners() {
  if (activeMaxTimer) {
    clearTimeout(activeMaxTimer);
    activeMaxTimer = null;
  }
  if (activeVisibilityHandler) {
    try {
      globalThis.document?.removeEventListener?.('visibilitychange', activeVisibilityHandler);
    } catch {
      // Ignore remove errors.
    }
    activeVisibilityHandler = null;
  }
}

function stopEchoPlayback() {
  if (activeEchoCleanup) {
    const cleanup = activeEchoCleanup;
    activeEchoCleanup = null;
    try {
      cleanup();
    } catch {
      // Ignore cleanup errors.
    }
  }
  revokeEchoObjectUrl();
}

function getEchoAudioContext() {
  if (echoAudioCtx && echoAudioCtx.state !== 'closed') return echoAudioCtx;
  const Ctor =
    globalThis.AudioContext ??
    globalThis.webkitAudioContext ??
    globalThis.window?.AudioContext ??
    globalThis.window?.webkitAudioContext ??
    null;
  if (!Ctor) return null;
  try {
    echoAudioCtx = new Ctor();
    return echoAudioCtx;
  } catch {
    echoAudioCtx = null;
    return null;
  }
}

/**
 * Returns true if the current environment supports local microphone recording.
 */
export function isMicSupported() {
  const nav = globalThis.navigator;
  return Boolean(
    nav &&
      nav.mediaDevices &&
      typeof nav.mediaDevices.getUserMedia === 'function' &&
      typeof globalThis.MediaRecorder === 'function'
  );
}

/**
 * Starts a local-only recording session capped at 8000ms.
 * Auto-stops on visibilitychange or handle.stop(), releasing all mic tracks.
 */
export function startRecording(opts = {}) {
  stopAll();
  const token = ++activeRecordToken;
  const maxMs = Math.min(MAX_RECORD_MS, Math.max(200, Number(opts.maxMs) || MAX_RECORD_MS));
  let stopped = false;

  let resolveDone;
  const done = new Promise((resolve) => {
    resolveDone = resolve;
  });

  const finish = (result) => {
    if (token === activeRecordToken) {
      clearActiveTimersAndListeners();
      stopStreamTracks(activeStream);
      activeStream = null;
      activeRecorder = null;
      setAudioSessionType('playback');
    }
    try {
      opts.onStop?.(result);
    } catch {
      // Ignore caller callback errors.
    }
    resolveDone(result);
  };

  const stop = () => {
    if (stopped) return;
    stopped = true;
    if (token !== activeRecordToken) return;

    clearActiveTimersAndListeners();

    const rec = activeRecorder;
    if (rec && rec.state && rec.state !== 'inactive') {
      try {
        rec.stop();
        return;
      } catch {
        // Fall through to track shutdown.
      }
    }
    stopStreamTracks(activeStream);
    activeStream = null;
    activeRecorder = null;
    setAudioSessionType('playback');
    finish({ hasEcho: Boolean(lastEchoBuffer), reason: 'stopped' });
  };

  if (!isMicSupported()) {
    const err = new Error('Microphone recording is not supported in this browser.');
    try {
      opts.onError?.(err);
    } catch {
      // Ignore callback error.
    }
    finish({ hasEcho: false, reason: 'unsupported' });
    return { stop, done };
  }

  const run = async () => {
    setAudioSessionType('play-and-record');
    let stream;
    try {
      stream = await globalThis.navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      if (token === activeRecordToken) {
        setAudioSessionType('playback');
      }
      try {
        opts.onError?.(err);
      } catch {
        // Ignore callback error.
      }
      finish({ hasEcho: false, reason: 'denied' });
      return;
    }

    if (stopped || token !== activeRecordToken) {
      stopStreamTracks(stream);
      setAudioSessionType('playback');
      finish({ hasEcho: false, reason: 'cancelled' });
      return;
    }

    activeStream = stream;
    const chunks = [];
    let recorder;
    try {
      recorder = new globalThis.MediaRecorder(stream);
    } catch (err) {
      stopStreamTracks(stream);
      activeStream = null;
      setAudioSessionType('playback');
      try {
        opts.onError?.(err);
      } catch {
        // Ignore callback error.
      }
      finish({ hasEcho: false, reason: 'recorder_error' });
      return;
    }

    activeRecorder = recorder;
    let finalReason = 'stopped';

    recorder.ondataavailable = (event) => {
      if (event && event.data && event.data.size > 0) {
        chunks.push(event.data);
      }
    };

    recorder.onerror = (err) => {
      finalReason = 'recorder_error';
      try {
        opts.onError?.(err);
      } catch {
        // Ignore callback error.
      }
      stop();
    };

    recorder.onstop = async () => {
      stopStreamTracks(stream);
      if (token === activeRecordToken) {
        clearActiveTimersAndListeners();
        activeStream = null;
        activeRecorder = null;
        setAudioSessionType('playback');
      }
      if (chunks.length > 0 && typeof globalThis.Blob === 'function') {
        try {
          const mimeType = recorder.mimeType || chunks[0].type || 'audio/webm';
          const blob = new globalThis.Blob(chunks, { type: mimeType });
          const buffer = await blob.arrayBuffer();
          if (token === activeRecordToken && buffer && buffer.byteLength > 0) {
            lastEchoBuffer = buffer;
            lastEchoMime = mimeType;
            finish({ hasEcho: true, bytes: buffer.byteLength, reason: finalReason });
            return;
          }
        } catch {
          // Fall through with no echo saved.
        }
      }
      finish({ hasEcho: false, reason: finalReason });
    };

    const doc = globalThis.document;
    if (doc && typeof doc.addEventListener === 'function') {
      activeVisibilityHandler = () => {
        if (doc.visibilityState === 'hidden') {
          finalReason = 'hidden';
          stop();
        }
      };
      doc.addEventListener('visibilitychange', activeVisibilityHandler);
    }

    activeMaxTimer = setTimeout(() => {
      finalReason = 'max_duration';
      stop();
    }, maxMs);

    try {
      recorder.start();
      opts.onStart?.();
    } catch (err) {
      finalReason = 'recorder_error';
      try {
        opts.onError?.(err);
      } catch {
        // Ignore callback error.
      }
      stop();
    }
  };

  run().catch(() => finish({ hasEcho: false, reason: 'error' }));
  return { stop, done };
}

/**
 * Plays the last in-memory echo ArrayBuffer locally.
 * Uses Web Audio decodeAudioData on a copy first, with local blob: Audio fallback.
 */
export async function playLastEcho(opts = {}) {
  stopEchoPlayback();
  if (!lastEchoBuffer || lastEchoBuffer.byteLength === 0) {
    try {
      opts.onEnd?.();
    } catch {
      // Ignore callback error.
    }
    return { played: false, stop: () => {} };
  }

  const ctx = getEchoAudioContext();
  if (ctx && typeof ctx.decodeAudioData === 'function' && typeof ctx.createBufferSource === 'function') {
    try {
      if (ctx.state === 'suspended' || ctx.state === 'interrupted') {
        await ctx.resume?.();
      }
      // Always decode a copy so lastEchoBuffer stays intact for replays.
      const decoded = await ctx.decodeAudioData(lastEchoBuffer.slice(0));
      const source = ctx.createBufferSource();
      source.buffer = decoded;
      source.connect(ctx.destination);

      let settled = false;
      let resolveDone;
      const done = new Promise((resolve) => {
        resolveDone = resolve;
      });
      const stop = () => {
        if (settled) return;
        settled = true;
        source.onended = null;
        try {
          source.stop?.();
          source.disconnect?.();
        } catch {
          // Ignore stop errors.
        }
        if (activeEchoCleanup === stop) activeEchoCleanup = null;
        try {
          opts.onEnd?.();
        } catch {
          // Ignore callback error.
        }
        resolveDone();
      };

      activeEchoCleanup = stop;
      source.onended = stop;
      source.start(0);
      return { played: true, stop, done };
    } catch {
      // Fall through to local blob: HTMLAudioElement playback.
    }
  }

  const AudioCtor = globalThis.Audio ?? globalThis.window?.Audio ?? null;
  if (
    AudioCtor &&
    typeof globalThis.Blob === 'function' &&
    typeof globalThis.URL?.createObjectURL === 'function'
  ) {
    try {
      const blob = new globalThis.Blob([lastEchoBuffer], { type: lastEchoMime });
      const blobUrl = globalThis.URL.createObjectURL(blob);
      activeEchoObjectUrl = blobUrl;
      const el = new AudioCtor(blobUrl);

      let settled = false;
      let resolveDone;
      const done = new Promise((resolve) => {
        resolveDone = resolve;
      });
      const stop = () => {
        if (settled) return;
        settled = true;
        el.onended = null;
        el.onerror = null;
        try {
          el.pause?.();
        } catch {
          // Ignore pause error.
        }
        revokeEchoObjectUrl();
        if (activeEchoCleanup === stop) activeEchoCleanup = null;
        try {
          opts.onEnd?.();
        } catch {
          // Ignore callback error.
        }
        resolveDone();
      };

      activeEchoCleanup = stop;
      el.onended = stop;
      el.onerror = stop;
      const playRes = el.play?.();
      if (playRes && typeof playRes.catch === 'function') {
        playRes.catch(() => stop());
      }
      return { played: true, stop, done };
    } catch {
      revokeEchoObjectUrl();
    }
  }

  try {
    opts.onEnd?.();
  } catch {
    // Ignore callback error.
  }
  return { played: false, stop: () => {}, done: Promise.resolve() };
}

/**
 * Clears the in-memory echo buffer and stops any active echo playback.
 */
export function clearEcho() {
  stopEchoPlayback();
  lastEchoBuffer = null;
  lastEchoMime = 'audio/webm';
}

/**
 * Stops active microphone recording, releases all tracks, and stops echo playback.
 */
export function stopAll() {
  activeRecordToken += 1;
  clearActiveTimersAndListeners();
  const wasRecording = Boolean(activeStream || activeRecorder);
  if (activeRecorder && activeRecorder.state && activeRecorder.state !== 'inactive') {
    try {
      activeRecorder.stop();
    } catch {
      // Ignore stop error.
    }
  }
  stopStreamTracks(activeStream);
  activeStream = null;
  activeRecorder = null;
  if (wasRecording) {
    setAudioSessionType('playback');
  }
  stopEchoPlayback();
}
