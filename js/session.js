// Spanish Latte pure learning engine (ES module, zero DOM).
// Leitner SRS, defensive dual-door persistence, UTF-8 LATTE1. backup/restore,
// and confusability-safe planners for Listen, Match, Build, and Dialogue.

import {
  UNITS,
  UNIT_BY_ID,
  CARDS,
  CARD_BY_ID,
  PHONICS_IDS,
  PHRASES,
  DIALOGUES,
  TOO_ALIKE,
} from './words.js';
import { LESSONS, lessonFlags } from './lesson.js';

export const GAP = Object.freeze([0, 1, 3, 7, 15]);
export const KNOWN_BOX = 3;
export const STORAGE_KEYS = Object.freeze({
  child: 'sl1-child',
  adult: 'sl1-adult',
  prefs: 'sl1-prefs',
});
export const BACKUP_PREFIX = 'LATTE1.';

const MAX_BOX = 5;
const MAX_SAFE_COUNT = 1_000_000_000;
const MAX_TIMESTAMP = 1e15;
const MAX_BACKUP_BYTES = 262_144;
const CHILD_ROUND_LENGTH = 6;
const ADULT_ROUND_LENGTH = 10;
const FORBIDDEN_KEYS = new Set(['__proto__', 'constructor', 'prototype']);

const memoryStore = new Map();

// Symmetric null-prototype lookup for visual and phonetic confusables.
const TOO_ALIKE_MAP = Object.create(null);
for (const pair of TOO_ALIKE) {
  if (!Array.isArray(pair) || pair.length !== 2) continue;
  const [a, b] = pair;
  if (typeof a !== 'string' || typeof b !== 'string') continue;
  if (!TOO_ALIKE_MAP[a]) TOO_ALIKE_MAP[a] = new Set();
  if (!TOO_ALIKE_MAP[b]) TOO_ALIKE_MAP[b] = new Set();
  TOO_ALIKE_MAP[a].add(b);
  TOO_ALIKE_MAP[b].add(a);
}

const DIALOGUE_BY_ID = Object.create(null);
for (const dlg of DIALOGUES) {
  DIALOGUE_BY_ID[dlg.id] = dlg;
}

const TRACK_UNIT_IDS = {
  child: UNITS.filter((u) => u.track === 'child').map((u) => u.id),
  adult: UNITS.filter((u) => u.track === 'adult').map((u) => u.id),
};

const TRACK_CARD_IDS = {
  child: CARDS.filter((c) => c.track === 'child').map((c) => c.id),
  adult: CARDS.filter((c) => c.track === 'adult').map((c) => c.id),
};

function normalizeTrack(track) {
  return track === 'adult' ? 'adult' : 'child';
}

function isPlainObject(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
  const proto = Object.getPrototypeOf(value);
  return proto === Object.prototype || proto === null;
}

function isValidNonNegInt(value, max = MAX_SAFE_COUNT) {
  return (
    typeof value === 'number' &&
    Number.isFinite(value) &&
    Number.isInteger(value) &&
    value >= 0 &&
    value <= max
  );
}

function isCardAllowedForTrack(cardId, track) {
  if (typeof cardId !== 'string' || !Object.hasOwn(CARD_BY_ID, cardId)) {
    return false;
  }
  const card = CARD_BY_ID[cardId];
  return card.track === track || card.track === 'shared';
}

function isUnitAllowedForTrack(unitId, track) {
  if (typeof unitId !== 'string' || !Object.hasOwn(UNIT_BY_ID, unitId)) {
    return false;
  }
  return UNIT_BY_ID[unitId].track === track;
}

function safeParseJson(raw, { rejectForbiddenKeys = false } = {}) {
  if (typeof raw !== 'string') return { ok: true, value: raw };
  try {
    let sawForbidden = false;
    const value = JSON.parse(raw, (key, val) => {
      if (rejectForbiddenKeys && FORBIDDEN_KEYS.has(key)) {
        sawForbidden = true;
      }
      return val;
    });
    if (sawForbidden) {
      return { ok: false, error: 'Backup contains forbidden object keys.' };
    }
    if (rejectForbiddenKeys && hasForbiddenKeyInRawJson(raw)) {
      return { ok: false, error: 'Backup contains forbidden object keys.' };
    }
    return { ok: true, value };
  } catch {
    return { ok: false, error: 'Backup JSON could not be parsed.' };
  }
}

function hasForbiddenKeyInRawJson(raw) {
  return /"(?:__proto__|constructor|prototype)"\s*:/.test(raw);
}

function sanitizeCardProgress(raw) {
  if (!isPlainObject(raw)) return null;
  if (!isValidNonNegInt(raw.box, MAX_BOX)) return null;

  const wins = isValidNonNegInt(raw.wins, 100) ? Math.min(1, raw.wins) : 0;
  const nextDue = isValidNonNegInt(raw.nextDue) ? raw.nextDue : 0;
  const lastSeen = isValidNonNegInt(raw.lastSeen) ? raw.lastSeen : 0;
  const missed = raw.missed === true;
  const hits = isValidNonNegInt(raw.hits) ? raw.hits : 0;
  const misses = isValidNonNegInt(raw.misses) ? raw.misses : 0;

  return { box: raw.box, wins, nextDue, lastSeen, missed, hits, misses };
}

function cloneCards(cards) {
  const out = {};
  for (const key of Object.keys(cards)) {
    if (FORBIDDEN_KEYS.has(key)) continue;
    out[key] = { ...cards[key] };
  }
  return out;
}

function getSafeStorage(explicitStorage) {
  if (explicitStorage !== undefined) return explicitStorage;
  try {
    return globalThis.localStorage ?? null;
  } catch {
    return null;
  }
}

/**
 * Returns true if localStorage (or an injected storage object) is usable.
 */
export function hasStorage(explicitStorage) {
  const store = getSafeStorage(explicitStorage);
  if (!store || typeof store.setItem !== 'function' || typeof store.removeItem !== 'function') {
    return false;
  }
  const probeKey = '__sl1_storage_probe__';
  try {
    store.setItem(probeKey, '1');
    const ok = typeof store.getItem !== 'function' || store.getItem(probeKey) === '1';
    store.removeItem(probeKey);
    return ok;
  } catch {
    return false;
  }
}

/**
 * Creates a clean default state for the given track ('child' or 'adult').
 */
export function defaultState(track = 'child') {
  return {
    v: 1,
    track: normalizeTrack(track),
    visit: 0,
    cards: {},
    unitsCompleted: [],
    updatedAt: 0,
  };
}

/**
 * Creates default learner preferences shared across doors.
 */
export function defaultPrefs() {
  return {
    v: 1,
    lastDoor: null,
    chimes: true,
    syllables: { child: true, adult: true },
    showEnglish: { child: false, adult: true },
    micEnabled: true,
  };
}

/**
 * Defensively validates and sanitises persisted track state.
 * Never throws; drops unknown card IDs, bad numbers, and invalid keys.
 */
export function readState(raw, track = 'child') {
  const safeTrack = normalizeTrack(track);
  const base = defaultState(safeTrack);
  if (raw === null || raw === undefined) return base;

  const parsed = safeParseJson(raw);
  if (!parsed.ok || !isPlainObject(parsed.value)) return base;
  const obj = parsed.value;
  if (obj.v !== 1) return base;

  const visit = isValidNonNegInt(obj.visit) ? obj.visit : 0;
  const updatedAt = isValidNonNegInt(obj.updatedAt, MAX_TIMESTAMP) ? obj.updatedAt : 0;

  const cards = {};
  if (isPlainObject(obj.cards)) {
    for (const cardId of Object.keys(obj.cards)) {
      if (FORBIDDEN_KEYS.has(cardId)) continue;
      if (!isCardAllowedForTrack(cardId, safeTrack)) continue;
      const entry = sanitizeCardProgress(obj.cards[cardId]);
      if (entry) {
        cards[cardId] = entry;
      }
    }
  }

  const unitsCompleted = [];
  const seenUnits = new Set();
  if (Array.isArray(obj.unitsCompleted)) {
    for (const unitId of obj.unitsCompleted) {
      if (isUnitAllowedForTrack(unitId, safeTrack) && !seenUnits.has(unitId)) {
        seenUnits.add(unitId);
        unitsCompleted.push(unitId);
      }
    }
  }

  return {
    v: 1,
    track: safeTrack,
    visit,
    cards,
    unitsCompleted,
    updatedAt,
    ...lessonFlags(obj),
  };
}

/**
 * Defensively validates and sanitises user preferences.
 * Never throws; drops unknown keys and invalid types.
 */
export function readPrefs(raw) {
  const base = defaultPrefs();
  if (raw === null || raw === undefined) return base;

  const parsed = safeParseJson(raw);
  if (!parsed.ok || !isPlainObject(parsed.value)) return base;
  const obj = parsed.value;
  if (obj.v !== 1) return base;

  const lastDoor = obj.lastDoor === 'child' || obj.lastDoor === 'adult' ? obj.lastDoor : null;
  const chimes = typeof obj.chimes === 'boolean' ? obj.chimes : base.chimes;
  const micEnabled = typeof obj.micEnabled === 'boolean' ? obj.micEnabled : base.micEnabled;

  const rawSyllables = isPlainObject(obj.syllables) ? obj.syllables : {};
  const rawShowEnglish = isPlainObject(obj.showEnglish) ? obj.showEnglish : {};

  return {
    v: 1,
    lastDoor,
    chimes,
    syllables: {
      child: typeof rawSyllables.child === 'boolean' ? rawSyllables.child : base.syllables.child,
      adult: typeof rawSyllables.adult === 'boolean' ? rawSyllables.adult : base.syllables.adult,
    },
    showEnglish: {
      child:
        typeof rawShowEnglish.child === 'boolean' ? rawShowEnglish.child : base.showEnglish.child,
      adult:
        typeof rawShowEnglish.adult === 'boolean' ? rawShowEnglish.adult : base.showEnglish.adult,
    },
    micEnabled,
  };
}

function mergeCardEntry(existing, incoming) {
  if (incoming.lastSeen !== existing.lastSeen) {
    return incoming.lastSeen > existing.lastSeen ? { ...incoming } : { ...existing };
  }
  const existingActivity = existing.hits + existing.misses;
  const incomingActivity = incoming.hits + incoming.misses;
  if (incomingActivity !== existingActivity) {
    return incomingActivity > existingActivity ? { ...incoming } : { ...existing };
  }
  return { ...incoming };
}

function mergeStates(existing, incoming, now) {
  const track = incoming.track;
  const cards = {};
  const allIds = new Set([...Object.keys(existing.cards), ...Object.keys(incoming.cards)]);
  for (const id of allIds) {
    const a = existing.cards[id];
    const b = incoming.cards[id];
    if (a && b) {
      cards[id] = mergeCardEntry(a, b);
    } else {
      cards[id] = { ...(b || a) };
    }
  }

  const unitsCompleted = [];
  const seenUnits = new Set();
  for (const id of [...existing.unitsCompleted, ...incoming.unitsCompleted]) {
    if (isUnitAllowedForTrack(id, track) && !seenUnits.has(id)) {
      seenUnits.add(id);
      unitsCompleted.push(id);
    }
  }

  const updatedAt = Math.max(
    existing.updatedAt,
    incoming.updatedAt,
    isValidNonNegInt(now, MAX_TIMESTAMP) ? now : 0
  );

  return {
    v: 1,
    track,
    visit: Math.max(existing.visit, incoming.visit),
    cards,
    unitsCompleted,
    updatedAt,
    ...lessonFlags(existing, incoming),
  };
}

/**
 * Loads track state from storage, falling back safely to in-memory storage.
 */
export function loadTrackState(track = 'child', explicitStorage) {
  const safeTrack = normalizeTrack(track);
  const key = STORAGE_KEYS[safeTrack];
  const store = getSafeStorage(explicitStorage);

  if (store && typeof store.getItem === 'function') {
    try {
      const raw = store.getItem(key);
      if (raw !== null && raw !== undefined) {
        return readState(raw, safeTrack);
      }
      return defaultState(safeTrack);
    } catch {
      // Fall through to in-memory fallback for private browsing / blocked storage.
    }
  }

  if (memoryStore.has(key)) {
    return readState(memoryStore.get(key), safeTrack);
  }
  return defaultState(safeTrack);
}

/**
 * Saves track state with cross-tab safe merge writes and in-memory fallback.
 * Pass { replace: true } when explicitly resetting or restoring a backup.
 */
export function saveTrackState(state, opts = {}) {
  const safeTrack = normalizeTrack(state?.track);
  const key = STORAGE_KEYS[safeTrack];
  const incoming = readState(state, safeTrack);
  const now = isValidNonNegInt(opts.now, MAX_TIMESTAMP) ? opts.now : Date.now();
  const replace = opts.replace === true;
  const store = getSafeStorage(opts.storage);

  let existing = null;
  if (!replace) {
    if (store && typeof store.getItem === 'function') {
      try {
        const raw = store.getItem(key);
        if (raw !== null && raw !== undefined) {
          existing = readState(raw, safeTrack);
        }
      } catch {
        existing = memoryStore.has(key) ? readState(memoryStore.get(key), safeTrack) : null;
      }
    } else if (memoryStore.has(key)) {
      existing = readState(memoryStore.get(key), safeTrack);
    }
  }

  const next = existing
    ? mergeStates(existing, incoming, now)
    : { ...incoming, updatedAt: Math.max(incoming.updatedAt, now) };
  const serialised = JSON.stringify(next);

  memoryStore.set(key, serialised);
  if (store && typeof store.setItem === 'function') {
    try {
      store.setItem(key, serialised);
    } catch {
      // Storage full or blocked; in-memory copy already updated.
    }
  }
  return next;
}

/**
 * Loads shared preferences from storage with safe in-memory fallback.
 */
export function loadPrefs(explicitStorage) {
  const key = STORAGE_KEYS.prefs;
  const store = getSafeStorage(explicitStorage);

  if (store && typeof store.getItem === 'function') {
    try {
      const raw = store.getItem(key);
      if (raw !== null && raw !== undefined) {
        return readPrefs(raw);
      }
      return defaultPrefs();
    } catch {
      // Fall through to in-memory fallback.
    }
  }

  if (memoryStore.has(key)) {
    return readPrefs(memoryStore.get(key));
  }
  return defaultPrefs();
}

/**
 * Saves shared preferences with safe in-memory fallback.
 */
export function savePrefs(prefs, opts = {}) {
  const key = STORAGE_KEYS.prefs;
  const clean = readPrefs(prefs);
  const serialised = JSON.stringify(clean);
  const store = getSafeStorage(opts.storage);

  memoryStore.set(key, serialised);
  if (store && typeof store.setItem === 'function') {
    try {
      store.setItem(key, serialised);
    } catch {
      // Storage full or blocked; in-memory copy already updated.
    }
  }
  return clean;
}

function bytesToBase64(bytes) {
  let binary = '';
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
  }
  return btoa(binary);
}

function decodeStrictBase64(encoded) {
  if (!encoded || encoded.length > MAX_BACKUP_BYTES * 2) {
    return { ok: false, error: 'Backup code length is invalid.' };
  }
  if (/\s/.test(encoded)) {
    return { ok: false, error: 'Backup code contains unexpected whitespace.' };
  }

  const hasStd = /[+/]/.test(encoded);
  const hasUrl = /[-_]/.test(encoded);
  if (hasStd && hasUrl) {
    return { ok: false, error: 'Backup code mixes base64 and base64url characters.' };
  }

  let std;
  if (hasUrl || (!hasStd && !encoded.includes('='))) {
    if (!/^[A-Za-z0-9_-]+={0,2}$/.test(encoded)) {
      return { ok: false, error: 'Backup code contains invalid characters.' };
    }
    const eqIndex = encoded.indexOf('=');
    const body = eqIndex === -1 ? encoded : encoded.slice(0, eqIndex);
    const pad = eqIndex === -1 ? '' : encoded.slice(eqIndex);
    if (body.length % 4 === 1) {
      return { ok: false, error: 'Backup code has invalid base64 length.' };
    }
    if (pad.length > 0 && (body.length + pad.length) % 4 !== 0) {
      return { ok: false, error: 'Backup code has invalid base64 padding.' };
    }
    std = body.replace(/-/g, '+').replace(/_/g, '/');
    const rem = std.length % 4;
    if (rem === 2) std += '==';
    else if (rem === 3) std += '=';
  } else {
    if (!/^[A-Za-z0-9+/]+={0,2}$/.test(encoded)) {
      return { ok: false, error: 'Backup code contains invalid base64 characters.' };
    }
    if (encoded.length % 4 !== 0) {
      return { ok: false, error: 'Backup code has invalid base64 padding.' };
    }
    std = encoded;
  }

  let binary;
  try {
    binary = atob(std);
  } catch {
    return { ok: false, error: 'Backup code could not be base64 decoded.' };
  }

  if (binary.length > MAX_BACKUP_BYTES) {
    return { ok: false, error: 'Backup code exceeds the maximum allowed size.' };
  }

  // Reject non-canonical trailing bits in padded base64.
  if (btoa(binary) !== std) {
    return { ok: false, error: 'Backup code has non-canonical base64 padding bits.' };
  }

  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return { ok: true, bytes };
}

function validateBackupStateStrict(obj, expectedTrack) {
  if (!isPlainObject(obj)) return { ok: false, error: `Backup ${expectedTrack} state is missing.` };
  if (obj.v !== 1) return { ok: false, error: `Backup ${expectedTrack} version is unsupported.` };
  if (obj.track !== expectedTrack) {
    return { ok: false, error: `Backup ${expectedTrack} track label does not match.` };
  }
  if (!isValidNonNegInt(obj.visit)) {
    return { ok: false, error: `Backup ${expectedTrack} visit count is invalid.` };
  }
  if (obj.updatedAt !== undefined && !isValidNonNegInt(obj.updatedAt, MAX_TIMESTAMP)) {
    return { ok: false, error: `Backup ${expectedTrack} timestamp is invalid.` };
  }
  if (!isPlainObject(obj.cards)) {
    return { ok: false, error: `Backup ${expectedTrack} cards map is invalid.` };
  }
  for (const cardId of Object.keys(obj.cards)) {
    if (FORBIDDEN_KEYS.has(cardId)) {
      return { ok: false, error: 'Backup contains forbidden card key.' };
    }
    const entry = obj.cards[cardId];
    if (!isPlainObject(entry)) {
      return { ok: false, error: `Backup card entry "${cardId}" is invalid.` };
    }
    if (!isValidNonNegInt(entry.box, MAX_BOX)) {
      return { ok: false, error: `Backup card "${cardId}" has invalid box value.` };
    }
    if (entry.wins !== undefined && !isValidNonNegInt(entry.wins, 1)) {
      return { ok: false, error: `Backup card "${cardId}" has invalid wins value.` };
    }
    if (entry.nextDue !== undefined && !isValidNonNegInt(entry.nextDue)) {
      return { ok: false, error: `Backup card "${cardId}" has invalid nextDue value.` };
    }
    if (entry.lastSeen !== undefined && !isValidNonNegInt(entry.lastSeen)) {
      return { ok: false, error: `Backup card "${cardId}" has invalid lastSeen value.` };
    }
    if (entry.missed !== undefined && typeof entry.missed !== 'boolean') {
      return { ok: false, error: `Backup card "${cardId}" has invalid missed flag.` };
    }
    if (entry.hits !== undefined && !isValidNonNegInt(entry.hits)) {
      return { ok: false, error: `Backup card "${cardId}" has invalid hits value.` };
    }
    if (entry.misses !== undefined && !isValidNonNegInt(entry.misses)) {
      return { ok: false, error: `Backup card "${cardId}" has invalid misses value.` };
    }
  }
  for (const { n, flag } of LESSONS) {
    if (obj[flag] !== undefined && typeof obj[flag] !== 'boolean') {
      return { ok: false, error: `Backup ${expectedTrack} lesson ${n} flag is invalid.` };
    }
  }
  if (!Array.isArray(obj.unitsCompleted)) {
    return { ok: false, error: `Backup ${expectedTrack} completed units list is invalid.` };
  }
  for (const unitId of obj.unitsCompleted) {
    if (typeof unitId !== 'string') {
      return { ok: false, error: `Backup ${expectedTrack} completed unit ID is invalid.` };
    }
  }
  return { ok: true };
}

function validateBackupPrefsStrict(obj) {
  if (!isPlainObject(obj)) return { ok: false, error: 'Backup preferences are missing.' };
  if (obj.v !== 1) return { ok: false, error: 'Backup preferences version is unsupported.' };
  if (obj.lastDoor !== null && obj.lastDoor !== 'child' && obj.lastDoor !== 'adult') {
    return { ok: false, error: 'Backup lastDoor preference is invalid.' };
  }
  if (obj.chimes !== undefined && typeof obj.chimes !== 'boolean') {
    return { ok: false, error: 'Backup chimes preference is invalid.' };
  }
  if (obj.micEnabled !== undefined && typeof obj.micEnabled !== 'boolean') {
    return { ok: false, error: 'Backup micEnabled preference is invalid.' };
  }
  for (const group of ['syllables', 'showEnglish']) {
    if (obj[group] !== undefined) {
      if (!isPlainObject(obj[group])) {
        return { ok: false, error: `Backup ${group} preferences are invalid.` };
      }
      for (const door of ['child', 'adult']) {
        if (obj[group][door] !== undefined && typeof obj[group][door] !== 'boolean') {
          return { ok: false, error: `Backup ${group}.${door} preference is invalid.` };
        }
      }
    }
  }
  return { ok: true };
}

/**
 * Encodes child state, adult state, and preferences as a portable UTF-8 NFC LATTE1. string.
 */
export function encodeBackup(stateChild, stateAdult, prefs) {
  const payload = {
    v: 1,
    child: readState(stateChild, 'child'),
    adult: readState(stateAdult, 'adult'),
    prefs: readPrefs(prefs),
  };
  const json = JSON.stringify(payload).normalize('NFC');
  const bytes = new TextEncoder().encode(json);
  return BACKUP_PREFIX + bytesToBase64(bytes);
}

/**
 * Strictly decodes and validates a LATTE1. backup string without throwing.
 */
export function decodeBackup(code) {
  if (typeof code !== 'string') {
    return { ok: false, error: 'Backup code must be text.' };
  }
  const trimmed = code.trim();
  if (!trimmed.startsWith(BACKUP_PREFIX)) {
    return { ok: false, error: `Backup code must start with ${BACKUP_PREFIX}` };
  }
  const encoded = trimmed.slice(BACKUP_PREFIX.length);
  const decoded = decodeStrictBase64(encoded);
  if (!decoded.ok) return decoded;

  let json;
  try {
    json = new TextDecoder('utf-8', { fatal: true }).decode(decoded.bytes);
  } catch {
    return { ok: false, error: 'Backup code contains invalid UTF-8 bytes.' };
  }

  if (json !== json.normalize('NFC')) {
    return { ok: false, error: 'Backup code text must be UTF-8 NFC normalised.' };
  }

  const parsed = safeParseJson(json, { rejectForbiddenKeys: true });
  if (!parsed.ok) return parsed;
  const payload = parsed.value;
  if (!isPlainObject(payload) || payload.v !== 1) {
    return { ok: false, error: 'Backup payload version is not supported.' };
  }

  const childCheck = validateBackupStateStrict(payload.child, 'child');
  if (!childCheck.ok) return childCheck;
  const adultCheck = validateBackupStateStrict(payload.adult, 'adult');
  if (!adultCheck.ok) return adultCheck;
  const prefsCheck = validateBackupPrefsStrict(payload.prefs);
  if (!prefsCheck.ok) return prefsCheck;

  return {
    ok: true,
    child: readState(payload.child, 'child'),
    adult: readState(payload.adult, 'adult'),
    prefs: readPrefs(payload.prefs),
  };
}

/**
 * Derives calm 3-step mastery mark from Leitner SRS progress.
 */
export function masteryLevel(cardProgress) {
  if (!isPlainObject(cardProgress) || !isValidNonNegInt(cardProgress.box, MAX_BOX)) {
    return 'new';
  }
  if (cardProgress.box === 0) return 'heard';
  if (cardProgress.box >= KNOWN_BOX) return 'ready';
  return 'practiced';
}

/**
 * Marks a card as heard (box 0). Never downgrades heard, practiced, or ready cards.
 */
export function markHeard(state, cardId) {
  const safeTrack = normalizeTrack(state?.track);
  const base = readState(state, safeTrack);
  if (!isCardAllowedForTrack(cardId, safeTrack)) return base;
  if (Object.hasOwn(base.cards, cardId)) return base;

  const cards = cloneCards(base.cards);
  cards[cardId] = {
    box: 0,
    wins: 0,
    nextDue: base.visit,
    lastSeen: base.visit,
    missed: false,
    hits: 0,
    misses: 0,
  };
  return { ...base, cards };
}

/**
 * Records a learner answer under Leitner SRS rules:
 * - GAP = [0, 1, 3, 7, 15] mapped to boxes 1..5
 * - 2-visit confirmation to leave box 1 (wins: 0 -> 1 -> box 2 across distinct visits)
 * - Same-visit miss-then-hit guard (missed: true stays at box 1 until a future visit)
 */
export function recordAnswer(state, cardId, correct, opts = {}) {
  const safeTrack = normalizeTrack(state?.track);
  const base = readState(state, safeTrack);
  if (!isCardAllowedForTrack(cardId, safeTrack)) {
    return { state: base, promoted: false, hint: false };
  }

  const isCorrect = correct === true;
  const currentVisit = isValidNonNegInt(opts?.visit) ? opts.visit : base.visit;
  const hasPrev = Object.hasOwn(base.cards, cardId);
  const prev = hasPrev
    ? base.cards[cardId]
    : {
        box: 0,
        wins: 0,
        nextDue: currentVisit,
        lastSeen: currentVisit,
        missed: false,
        hits: 0,
        misses: 0,
      };

  const cards = cloneCards(base.cards);
  let nextEntry;
  let promoted = false;
  let hint = false;

  if (!isCorrect) {
    const sameVisitRepeatMiss = prev.missed && prev.lastSeen === currentVisit;
    const explicitMissCount = isValidNonNegInt(opts?.missCount, 1000) ? opts.missCount : 0;
    hint = sameVisitRepeatMiss || explicitMissCount >= 2;
    nextEntry = {
      box: 1,
      wins: 0,
      nextDue: currentVisit + GAP[0],
      lastSeen: currentVisit,
      missed: true,
      hits: prev.hits,
      misses: prev.misses + 1,
    };
  } else if (prev.missed && prev.lastSeen === currentVisit) {
    // Same-visit miss-then-hit guard: keep in box 1 for review next visit.
    nextEntry = {
      box: 1,
      wins: 0,
      nextDue: currentVisit + GAP[1],
      lastSeen: currentVisit,
      missed: true,
      hits: prev.hits + 1,
      misses: prev.misses,
    };
  } else if (!hasPrev || prev.box === 0) {
    nextEntry = {
      box: 1,
      wins: 0,
      nextDue: currentVisit + 1,
      lastSeen: currentVisit,
      missed: false,
      hits: prev.hits + 1,
      misses: prev.misses,
    };
    promoted = true;
  } else if (prev.lastSeen >= currentVisit && prev.hits > 0) {
    // Already answered cleanly during this visit; prevent multi-box jumps in one sitting.
    nextEntry = {
      ...prev,
      lastSeen: prev.lastSeen,
      hits: prev.hits + 1,
    };
  } else if (prev.box === 1) {
    if (prev.wins < 1) {
      nextEntry = {
        box: 1,
        wins: 1,
        nextDue: currentVisit + 1,
        lastSeen: currentVisit,
        missed: false,
        hits: prev.hits + 1,
        misses: prev.misses,
      };
      promoted = false;
    } else {
      nextEntry = {
        box: 2,
        wins: 0,
        nextDue: currentVisit + GAP[1],
        lastSeen: currentVisit,
        missed: false,
        hits: prev.hits + 1,
        misses: prev.misses,
      };
      promoted = true;
    }
  } else if (prev.box < MAX_BOX) {
    const newBox = prev.box + 1;
    nextEntry = {
      box: newBox,
      wins: 0,
      nextDue: currentVisit + GAP[newBox - 1],
      lastSeen: currentVisit,
      missed: false,
      hits: prev.hits + 1,
      misses: prev.misses,
    };
    promoted = true;
  } else {
    nextEntry = {
      box: MAX_BOX,
      wins: 0,
      nextDue: currentVisit + GAP[MAX_BOX - 1],
      lastSeen: currentVisit,
      missed: false,
      hits: prev.hits + 1,
      misses: prev.misses,
    };
    promoted = false;
  }

  cards[cardId] = nextEntry;
  const updatedAt = isValidNonNegInt(opts?.now, MAX_TIMESTAMP) ? opts.now : base.updatedAt;
  return {
    state: { ...base, cards, updatedAt },
    promoted,
    hint,
  };
}

/**
 * Ends a visit: increments the visit counter, clears same-visit miss flags,
 * and records valid unit completion without adding extra reward metrics.
 */
export function finishVisit(state, unitId = null) {
  const safeTrack = normalizeTrack(state?.track);
  const base = readState(state, safeTrack);
  const cards = cloneCards(base.cards);
  for (const cardId of Object.keys(cards)) {
    if (cards[cardId].missed) {
      cards[cardId].missed = false;
    }
  }

  const unitsCompleted = [...base.unitsCompleted];
  if (isUnitAllowedForTrack(unitId, safeTrack) && !unitsCompleted.includes(unitId)) {
    unitsCompleted.push(unitId);
  }

  return {
    ...base,
    visit: base.visit + 1,
    cards,
    unitsCompleted,
  };
}

/**
 * Returns cumulative mastery counts for a unit:
 * 0 <= ready <= practiced <= heard <= total.
 */
export function unitProgress(state, unitId) {
  if (typeof unitId !== 'string' || !Object.hasOwn(UNIT_BY_ID, unitId)) {
    return { total: 0, heard: 0, practiced: 0, ready: 0, pctReady: 0 };
  }
  const unit = UNIT_BY_ID[unitId];
  const base = readState(state, unit.track);
  const total = unit.cardIds.length;
  let heard = 0;
  let practiced = 0;
  let ready = 0;

  for (const cardId of unit.cardIds) {
    const level = masteryLevel(base.cards[cardId]);
    if (level === 'heard') {
      heard += 1;
    } else if (level === 'practiced') {
      heard += 1;
      practiced += 1;
    } else if (level === 'ready') {
      heard += 1;
      practiced += 1;
      ready += 1;
    }
  }

  return {
    total,
    heard,
    practiced,
    ready,
    pctReady: total > 0 ? Math.round((ready / total) * 100) : 0,
  };
}

/**
 * Summarises cumulative progress across all units in a track.
 */
export function trackSummary(state, track = 'child') {
  const safeTrack = normalizeTrack(track);
  const base = readState(state, safeTrack);
  let total = 0;
  let heard = 0;
  let practiced = 0;
  let ready = 0;
  const units = [];

  for (const unitId of TRACK_UNIT_IDS[safeTrack]) {
    const unit = UNIT_BY_ID[unitId];
    const progress = unitProgress(base, unitId);
    total += progress.total;
    heard += progress.heard;
    practiced += progress.practiced;
    ready += progress.ready;
    units.push({
      id: unit.id,
      unitId: unit.id,
      titleEn: unit.titleEn,
      titleEs: unit.titleEs,
      completed: base.unitsCompleted.includes(unit.id),
      ...progress,
    });
  }

  return {
    total,
    heard,
    practiced,
    ready,
    pctReady: total > 0 ? Math.round((ready / total) * 100) : 0,
    units,
  };
}

function hashSeed(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

function createMulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function toRng(rngOrSeed) {
  if (typeof rngOrSeed === 'function') return rngOrSeed;
  if (typeof rngOrSeed === 'number' && Number.isFinite(rngOrSeed)) {
    return createMulberry32(Math.floor(rngOrSeed) >>> 0);
  }
  if (typeof rngOrSeed === 'string') {
    return createMulberry32(hashSeed(rngOrSeed));
  }
  return Math.random;
}

function shuffle(items, rng) {
  const arr = [...items];
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    const idx = Math.max(0, Math.min(i, j));
    [arr[i], arr[idx]] = [arr[idx], arr[i]];
  }
  return arr;
}

function isConfusable(idA, idB) {
  if (idA === idB) return true;
  const set = TOO_ALIKE_MAP[idA];
  return Boolean(set && set.has(idB));
}

/**
 * Picks up to `count` distractors from `poolIds`, excluding `targetId`
 * and every symmetric TOO_ALIKE partner of `targetId`.
 * Prefers mutually non-confusable distractors when enough candidates exist.
 */
export function pickDistractors(targetId, poolIds, count, seed) {
  const wanted = Math.max(0, Math.floor(Number(count) || 0));
  if (wanted === 0 || !Array.isArray(poolIds)) return [];
  const rng = toRng(seed);

  const uniqueValid = [];
  const seen = new Set();
  for (const id of poolIds) {
    if (typeof id !== 'string' || seen.has(id)) continue;
    if (isConfusable(targetId, id)) continue;
    seen.add(id);
    uniqueValid.push(id);
  }

  const shuffled = shuffle(uniqueValid, rng);
  const picked = [];
  const fallback = [];

  for (const id of shuffled) {
    if (picked.length >= wanted) break;
    if (picked.every((existing) => !isConfusable(existing, id))) {
      picked.push(id);
    } else {
      fallback.push(id);
    }
  }

  for (const id of fallback) {
    if (picked.length >= wanted) break;
    picked.push(id);
  }

  return picked;
}

function orderCardsForVisit(cardIds, state, rng) {
  const shuffled = shuffle(cardIds, rng);
  const duePracticed = [];
  const heardOnly = [];
  const unseen = [];
  const notDue = [];

  for (const id of shuffled) {
    const entry = state.cards[id];
    if (!entry) {
      unseen.push(id);
    } else if (entry.box === 0) {
      heardOnly.push(id);
    } else if (entry.nextDue <= state.visit) {
      duePracticed.push(id);
    } else {
      notDue.push(id);
    }
  }

  duePracticed.sort((a, b) => {
    const ea = state.cards[a];
    const eb = state.cards[b];
    if (ea.box !== eb.box) return ea.box - eb.box;
    return ea.lastSeen - eb.lastSeen;
  });

  notDue.sort((a, b) => state.cards[a].nextDue - state.cards[b].nextDue);

  return [...duePracticed, ...heardOnly, ...unseen, ...notDue];
}

/**
 * Plans a Listen & Tap round.
 * Child: 2 choices (3 once box >= KNOWN_BOX), up to 6 steps per visit.
 * Adult: 3 choices (4 once box >= KNOWN_BOX), up to 10 steps per visit.
 */
export function planListenRound(state, track = 'child', unitId = null, rngOrSeed) {
  const safeTrack = normalizeTrack(track);
  const base = readState(state, safeTrack);
  const rng = toRng(rngOrSeed);

  let primaryPool;
  let fallbackPool;
  if (unitId === 'sound') {
    primaryPool = [...PHONICS_IDS];
    fallbackPool = [...PHONICS_IDS];
  } else if (isUnitAllowedForTrack(unitId, safeTrack)) {
    primaryPool = [...UNIT_BY_ID[unitId].cardIds];
    fallbackPool = [...TRACK_CARD_IDS[safeTrack]];
  } else {
    primaryPool = [...TRACK_CARD_IDS[safeTrack]];
    fallbackPool = [...TRACK_CARD_IDS[safeTrack]];
  }

  const ordered = orderCardsForVisit(primaryPool, base, rng);
  const limit = safeTrack === 'child' ? CHILD_ROUND_LENGTH : ADULT_ROUND_LENGTH;
  const targets = ordered.slice(0, limit);

  const round = [];
  for (const cardId of targets) {
    const box = base.cards[cardId]?.box ?? 0;
    const totalChoices =
      safeTrack === 'child' ? (box >= KNOWN_BOX ? 3 : 2) : box >= KNOWN_BOX ? 4 : 3;
    const need = totalChoices - 1;

    const unitDistractors = pickDistractors(cardId, primaryPool, need, rng);
    let distractors = unitDistractors;
    if (distractors.length < need) {
      const topUpPool = fallbackPool.filter((id) => id !== cardId && !distractors.includes(id));
      const extra = pickDistractors(cardId, topUpPool, need - distractors.length, rng);
      distractors = [...distractors, ...extra];
    }

    round.push({
      cardId,
      choiceIds: shuffle([cardId, ...distractors], rng),
    });
  }
  return round;
}

function selectConflictFreeSet(candidates, needed) {
  const chosen = [];
  const used = new Set();

  function backtrack(startIdx) {
    if (chosen.length === needed) return true;
    const remaining = candidates.length - startIdx;
    if (chosen.length + remaining < needed) return false;

    for (let i = startIdx; i < candidates.length; i++) {
      const id = candidates[i];
      if (used.has(id)) continue;
      let ok = true;
      for (const prev of chosen) {
        if (isConfusable(prev, id)) {
          ok = false;
          break;
        }
      }
      if (!ok) continue;
      chosen.push(id);
      used.add(id);
      if (backtrack(i + 1)) return true;
      chosen.pop();
      used.delete(id);
    }
    return false;
  }

  if (backtrack(0)) return chosen;

  // Fallback: keep greedy maximal conflict-free subset if exact size is mathematically impossible.
  const greedy = [];
  for (const id of candidates) {
    if (greedy.length >= needed) break;
    if (greedy.every((prev) => !isConfusable(prev, id))) {
      greedy.push(id);
    }
  }
  return greedy;
}

/**
 * Plans a Match Pairs board with zero TOO_ALIKE pairs on the same board.
 * Child: 4 pairs; Adult: 6 pairs.
 */
export function planMatchRound(track = 'child', unitId = null, rngOrSeed) {
  const safeTrack = normalizeTrack(track);
  const rng = toRng(rngOrSeed);
  const pairCount = safeTrack === 'child' ? 4 : 6;

  let primaryPool;
  let extraPool;
  if (unitId === 'sound') {
    primaryPool = shuffle(PHONICS_IDS, rng);
    extraPool = [];
  } else if (isUnitAllowedForTrack(unitId, safeTrack)) {
    primaryPool = shuffle(UNIT_BY_ID[unitId].cardIds, rng);
    const inPrimary = new Set(primaryPool);
    extraPool = shuffle(
      TRACK_CARD_IDS[safeTrack].filter((id) => !inPrimary.has(id)),
      rng
    );
  } else {
    primaryPool = shuffle(TRACK_CARD_IDS[safeTrack], rng);
    extraPool = [];
  }

  // First try strictly inside the requested unit, then allow same-track fill if TOO_ALIKE is dense.
  let picked = selectConflictFreeSet(primaryPool, pairCount);
  if (picked.length < pairCount && extraPool.length > 0) {
    const combined = [...primaryPool, ...extraPool];
    picked = selectConflictFreeSet(combined, pairCount);
  }

  return picked.map((id) => {
    const card = CARD_BY_ID[id];
    return {
      id: card.id,
      cardId: card.id,
      es: card.es,
      en: card.en,
      artId: card.artId,
      gender: card.gender,
      article: card.article,
    };
  });
}

/**
 * Plans Lego sentence-builder puzzles for a track (optionally scoped to one unit).
 */
export function planBuildRound(track = 'child', unitId = null, rngOrSeed) {
  const safeTrack = normalizeTrack(track);
  const rng = toRng(rngOrSeed);

  let matching = PHRASES.filter((p) => p.track === safeTrack);
  if (unitId !== null && unitId !== undefined && unitId !== '') {
    matching = matching.filter((p) => p.unitId === unitId);
  }

  return matching.map((phrase) => {
    const answerIds = phrase.blocks.map((b) => b.id);
    const baseTiles = [
      ...phrase.blocks.map((b) => ({ ...b, isDistractor: false })),
      ...phrase.distractors.map((d) => ({ ...d, isDistractor: true })),
    ];

    let tiles = shuffle(baseTiles, rng);
    if (baseTiles.length > 1) {
      const startsSolved = answerIds.every((id, idx) => tiles[idx]?.id === id);
      if (startsSolved) {
        tiles = [...tiles.slice(1), tiles[0]];
      }
    }

    return {
      id: phrase.id,
      phraseId: phrase.id,
      track: phrase.track,
      unitId: phrase.unitId,
      en: phrase.en,
      es: phrase.es,
      audioId: phrase.audioId,
      artId: phrase.artId,
      answerIds,
      blocks: phrase.blocks.map((b) => ({ ...b })),
      distractors: phrase.distractors.map((d) => ({ ...d })),
      tiles,
    };
  });
}

/**
 * Returns a structured, detached turn sequence for a mini-dialogue.
 */
export function planDialogueRound(dialogueId) {
  if (typeof dialogueId !== 'string' || !Object.hasOwn(DIALOGUE_BY_ID, dialogueId)) {
    return null;
  }
  const dlg = DIALOGUE_BY_ID[dialogueId];
  return {
    id: dlg.id,
    dialogueId: dlg.id,
    track: dlg.track,
    unitId: dlg.unitId,
    titleEn: dlg.titleEn,
    titleEs: dlg.titleEs,
    sceneArtId: dlg.sceneArtId,
    turns: dlg.turns.map((turn, index) => ({
      index,
      id: turn.id,
      speaker: turn.speaker,
      speakerName: turn.speakerName,
      promptEs: turn.promptEs,
      promptEn: turn.promptEn,
      audioId: turn.audioId,
      choices: turn.choices.map((c) => ({ ...c })),
    })),
  };
}
