import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  UNITS,
  CARD_BY_ID,
  PHONICS_IDS,
  DIALOGUES,
  TOO_ALIKE,
} from '../js/words.js';
import {
  GAP,
  KNOWN_BOX,
  STORAGE_KEYS,
  BACKUP_PREFIX,
  defaultState,
  defaultPrefs,
  hasStorage,
  readState,
  readPrefs,
  loadTrackState,
  saveTrackState,
  loadPrefs,
  savePrefs,
  encodeBackup,
  decodeBackup,
  masteryLevel,
  markHeard,
  recordAnswer,
  finishVisit,
  unitProgress,
  trackSummary,
  pickDistractors,
  planListenRound,
  planMatchRound,
  planBuildRound,
  planDialogueRound,
} from '../js/session.js';
import {
  initAudio,
  unlockAudio,
  playClip,
  stopAudio,
  playSfx,
  getClipSource,
  getAudioStatus,
} from '../js/audio.js';
import {
  isMicSupported,
  startRecording,
  playLastEcho,
  clearEcho,
  stopAll,
} from '../js/record.js';

const FORBIDDEN_REWARD_KEYS = new Set([
  'coins',
  'gems',
  'stars',
  'streak',
  'streaks',
  'lives',
  'hearts',
  'xp',
  'trophy',
  'trophies',
  'shop',
  'wardrobe',
  'confetti',
  'loot',
  'leaderboard',
]);

const CONFLICT_MAP = new Map();
for (const [a, b] of TOO_ALIKE) {
  if (!CONFLICT_MAP.has(a)) CONFLICT_MAP.set(a, new Set());
  if (!CONFLICT_MAP.has(b)) CONFLICT_MAP.set(b, new Set());
  CONFLICT_MAP.get(a).add(b);
  CONFLICT_MAP.get(b).add(a);
}

function isConflict(a, b) {
  return a === b || (CONFLICT_MAP.get(a)?.has(b) ?? false);
}

function createSeededRng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function assertNoRewardKeys(obj, label) {
  if (!obj || typeof obj !== 'object') return;
  for (const key of Object.keys(obj)) {
    assert.equal(FORBIDDEN_REWARD_KEYS.has(key.toLowerCase()), false, `${label} has ${key}`);
    assertNoRewardKeys(obj[key], `${label}.${key}`);
  }
}

function makeMemoryStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
    _map: map,
  };
}

function makeThrowingStorage() {
  return {
    getItem: () => {
      throw new Error('SecurityError');
    },
    setItem: () => {
      throw new Error('QuotaExceededError');
    },
    removeItem: () => {
      throw new Error('SecurityError');
    },
  };
}

async function withPatchedGlobals(overrides, fn) {
  const saved = new Map();
  for (const [key, value] of Object.entries(overrides)) {
    saved.set(key, Object.getOwnPropertyDescriptor(globalThis, key));
    Object.defineProperty(globalThis, key, {
      configurable: true,
      writable: true,
      value,
    });
  }
  try {
    return await fn();
  } finally {
    for (const [key, desc] of saved.entries()) {
      if (desc) {
        Object.defineProperty(globalThis, key, desc);
      } else {
        delete globalThis[key];
      }
    }
  }
}

test('session constants, default shapes, zero reward bloat, and zero DOM references', () => {
  assert.deepEqual([...GAP], [0, 1, 3, 7, 15]);
  assert.equal(KNOWN_BOX, 3);
  assert.deepEqual(STORAGE_KEYS, {
    child: 'sl1-child',
    adult: 'sl1-adult',
    prefs: 'sl1-prefs',
  });
  assert.equal(BACKUP_PREFIX, 'LATTE1.');

  assert.deepEqual(defaultState('child'), {
    v: 1,
    track: 'child',
    visit: 0,
    cards: {},
    unitsCompleted: [],
    updatedAt: 0,
  });
  assert.deepEqual(defaultState('adult'), {
    v: 1,
    track: 'adult',
    visit: 0,
    cards: {},
    unitsCompleted: [],
    updatedAt: 0,
  });
  assert.deepEqual(defaultPrefs(), {
    v: 1,
    lastDoor: null,
    chimes: true,
    syllables: { child: true, adult: true },
    showEnglish: { child: false, adult: true },
    micEnabled: true,
  });
  assertNoRewardKeys(defaultState('child'), 'defaultState(child)');
  assertNoRewardKeys(defaultPrefs(), 'defaultPrefs');

  const src = readFileSync(new URL('../js/session.js', import.meta.url), 'utf8');
  assert.equal(/\b(?:window|document|HTMLElement|sessionStorage)\b/.test(src), false);
});

test('Leitner SRS: GAP, 2-visit confirmation, miss-then-hit guard, never downgrade', () => {
  let state = defaultState('child');
  const id = 'c1_hola';
  assert.equal(masteryLevel(state.cards[id]), 'new');

  // markHeard moves new -> heard (box 0), immutably.
  const heardState = markHeard(state, id);
  assert.equal(state.cards[id], undefined);
  assert.equal(heardState.cards[id].box, 0);
  assert.equal(masteryLevel(heardState.cards[id]), 'heard');
  assert.equal(markHeard(heardState, 'nonexistent_card').cards.nonexistent_card, undefined);
  assert.equal(markHeard(heardState, 'a1_cafe_con_leche').cards.a1_cafe_con_leche, undefined);

  // Visit 0: heard -> first clean hit -> box 1, wins 0, nextDue 1.
  let res = recordAnswer(heardState, id, true);
  assert.equal(res.promoted, true);
  assert.equal(res.hint, false);
  state = res.state;
  assert.equal(state.cards[id].box, 1);
  assert.equal(state.cards[id].wins, 0);
  assert.equal(state.cards[id].nextDue, 1);
  assert.equal(masteryLevel(state.cards[id]), 'practiced');

  // Same-visit duplicate hit must not jump boxes.
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(res.promoted, false);
  assert.equal(state.cards[id].box, 1);
  assert.equal(state.cards[id].wins, 0);

  // Visit 1: first confirmation win in box 1 -> wins 1, stays box 1.
  state = finishVisit(state, 'c1');
  assert.equal(state.visit, 1);
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(res.promoted, false);
  assert.equal(state.cards[id].box, 1);
  assert.equal(state.cards[id].wins, 1);
  assert.equal(state.cards[id].nextDue, 2);

  // markHeard never downgrades practiced card.
  assert.equal(markHeard(state, id).cards[id].box, 1);

  // Visit 2: second confirmation win -> promotes to box 2 (GAP[1] = 1).
  state = finishVisit(state, 'c1');
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(res.promoted, true);
  assert.equal(state.cards[id].box, 2);
  assert.equal(state.cards[id].wins, 0);
  assert.equal(state.cards[id].nextDue, 2 + GAP[1]);

  // Visit 3: box 2 -> box 3 (ready, GAP[2] = 3).
  state = finishVisit(state, 'c1');
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(state.cards[id].box, 3);
  assert.equal(state.cards[id].nextDue, 3 + GAP[2]);
  assert.equal(masteryLevel(state.cards[id]), 'ready');
  assert.equal(markHeard(state, id).cards[id].box, 3);

  // Visit 6: box 3 -> box 4 (GAP[3] = 7).
  state = { ...state, visit: 6 };
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(state.cards[id].box, 4);
  assert.equal(state.cards[id].nextDue, 6 + GAP[3]);

  // Visit 13: box 4 -> box 5 (GAP[4] = 15), and caps at 5.
  state = { ...state, visit: 13 };
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(state.cards[id].box, 5);
  assert.equal(state.cards[id].nextDue, 13 + GAP[4]);
  state = { ...state, visit: 28 };
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(res.promoted, false);
  assert.equal(state.cards[id].box, 5);
  assert.equal(state.cards[id].nextDue, 28 + GAP[4]);

  // Same-visit miss-then-hit guard: demotes to box 1, stays box 1 on retry hit.
  state = { ...state, visit: 30 };
  res = recordAnswer(state, id, false);
  assert.equal(res.hint, false);
  state = res.state;
  assert.equal(state.cards[id].box, 1);
  assert.equal(state.cards[id].wins, 0);
  assert.equal(state.cards[id].missed, true);
  assert.equal(state.cards[id].nextDue, 30 + GAP[0]);

  // Second miss in same visit triggers soft hint.
  res = recordAnswer(state, id, false);
  assert.equal(res.hint, true);
  state = res.state;

  // Hit in the same visit stays at box 1 with missed: true.
  res = recordAnswer(state, id, true);
  state = res.state;
  assert.equal(res.promoted, false);
  assert.equal(state.cards[id].box, 1);
  assert.equal(state.cards[id].wins, 0);
  assert.equal(state.cards[id].missed, true);
  assert.equal(state.cards[id].nextDue, 31);

  // Next visit clears missed flag and restarts 2-visit confirmation.
  state = finishVisit(state, 'a1'); // Wrong-track unit must be ignored.
  assert.equal(state.unitsCompleted.includes('a1'), false);
  assert.deepEqual(state.unitsCompleted, ['c1']);
  assert.equal(state.cards[id].missed, false);

  res = recordAnswer(state, id, true);
  assert.equal(res.state.cards[id].box, 1);
  assert.equal(res.state.cards[id].wins, 1);
});

test('fuzz: 400 seeded learners x 24 visits x 2 doors x 3 error rates', () => {
  const doors = ['child', 'adult'];
  const errorRates = [0, 0.25, 0.6];
  let totalVisitsSimulated = 0;

  for (const door of doors) {
    const trackUnits = UNITS.filter((u) => u.track === door);
    for (const errorRate of errorRates) {
      for (let learner = 0; learner < 400; learner++) {
        const rng = createSeededRng(
          (learner + 1) * 7919 + (door === 'adult' ? 101 : 17) + Math.round(errorRate * 1000)
        );
        let state = defaultState(door);
        const startUnit = trackUnits[learner % trackUnits.length];

        for (let visit = 0; visit < 24; visit++) {
          totalVisitsSimulated += 1;
          const unit = trackUnits[(learner + Math.floor(visit / 3)) % trackUnits.length];
          assert.equal(state.visit, visit);

          const round = planListenRound(state, door, unit.id, rng);
          const expectedMax = door === 'child' ? 6 : 10;
          assert.equal(round.length > 0 && round.length <= expectedMax, true);

          for (const step of round) {
            const prev = state.cards[step.cardId];
            const prevBox = prev?.box ?? 0;
            const expectedChoices =
              door === 'child' ? (prevBox >= KNOWN_BOX ? 3 : 2) : prevBox >= KNOWN_BOX ? 4 : 3;

            assert.equal(step.choiceIds.length, expectedChoices);
            assert.equal(new Set(step.choiceIds).size, expectedChoices);
            assert.equal(step.choiceIds.includes(step.cardId), true);
            for (const choiceId of step.choiceIds) {
              if (choiceId !== step.cardId) {
                assert.equal(isConflict(step.cardId, choiceId), false);
              }
            }

            if (!prev && rng() < 0.35) {
              state = markHeard(state, step.cardId);
              assert.equal(state.cards[step.cardId].box, 0);
            }

            const miss = rng() < errorRate;
            const beforeBox = state.cards[step.cardId]?.box ?? 0;
            const res = recordAnswer(state, step.cardId, !miss);
            state = res.state;
            const after = state.cards[step.cardId];

            assert.equal(Number.isInteger(after.box) && after.box >= 0 && after.box <= 5, true);
            assert.equal(after.wins === 0 || after.wins === 1, true);
            assert.equal(after.nextDue >= visit, true);

            if (miss) {
              assert.equal(after.box, 1);
              assert.equal(after.missed, true);
              // Retry hit in the same visit must never leave box 1.
              if (rng() < 0.5) {
                const retry = recordAnswer(state, step.cardId, true);
                state = retry.state;
                assert.equal(retry.promoted, false);
                assert.equal(state.cards[step.cardId].box, 1);
                assert.equal(state.cards[step.cardId].missed, true);
              }
            } else if (errorRate === 0) {
              assert.equal(after.box >= beforeBox, true);
            }

            // markHeard must never downgrade any card.
            const heardAgain = markHeard(state, step.cardId);
            assert.equal(heardAgain.cards[step.cardId].box, state.cards[step.cardId].box);
          }

          // Sample Match, Build, Dialogue planners and progress invariants periodically.
          if (visit === 0 || visit === 12 || visit === 23) {
            const matchPairs = planMatchRound(door, unit.id, rng);
            assert.equal(matchPairs.length, door === 'child' ? 4 : 6);
            for (let i = 0; i < matchPairs.length; i++) {
              for (let j = i + 1; j < matchPairs.length; j++) {
                assert.equal(isConflict(matchPairs[i].cardId, matchPairs[j].cardId), false);
              }
            }
          }

          if (learner < 20 && visit === 5) {
            const builds = planBuildRound(door, unit.id, rng);
            for (const b of builds) {
              assert.equal(b.tiles.length, b.blocks.length + b.distractors.length);
              assert.equal(b.answerIds.every((aid) => b.tiles.some((t) => t.id === aid)), true);
            }
            if (startUnit.dialogueId) {
              const dlg = planDialogueRound(startUnit.dialogueId);
              assert.ok(dlg && dlg.turns.length >= 3);
            }
          }

          state = finishVisit(state, unit.id);
          const prog = unitProgress(state, unit.id);
          assert.equal(0 <= prog.ready && prog.ready <= prog.practiced, true);
          assert.equal(prog.practiced <= prog.heard && prog.heard <= prog.total, true);
          assert.equal(prog.pctReady >= 0 && prog.pctReady <= 100, true);
        }

        const summary = trackSummary(state, door);
        assert.equal(summary.total, door === 'child' ? 66 : 60);
        assert.equal(summary.units.length, 6);
        assertNoRewardKeys(state, 'fuzz-state');
      }
    }
  }

  assert.equal(totalVisitsSimulated, 400 * 24 * 2 * 3);
});

test('planListenRound, planMatchRound, planBuildRound, and planDialogueRound edge cases', () => {
  let state = defaultState('child');
  assert.deepEqual(planListenRound(state, 'child', 'sound', 42).length, 6);
  const phBoard = planMatchRound('adult', 'sound', 99);
  assert.equal(phBoard.length, 6);
  for (let i = 0; i < phBoard.length; i++) {
    for (let j = i + 1; j < phBoard.length; j++) {
      assert.equal(isConflict(phBoard[i].cardId, phBoard[j].cardId), false);
    }
  }

  // Verify build round avoids starting already solved.
  for (const door of ['child', 'adult']) {
    const builds = planBuildRound(door, null, 123);
    assert.equal(builds.length > 0, true);
    for (const b of builds) {
      const startsSolved = b.answerIds.every((id, idx) => b.tiles[idx]?.id === id);
      assert.equal(startsSolved, false, `Phrase ${b.id} started already solved`);
    }
  }

  // Dialogue round returns detached copies and null for unknown ID.
  const dlg = planDialogueRound(DIALOGUES[0].id);
  assert.ok(dlg);
  assert.equal(dlg.turns.length, DIALOGUES[0].turns.length);
  dlg.turns[0].choices[0].textEs = 'mutated';
  assert.notEqual(DIALOGUES[0].turns[0].choices[0].textEs, 'mutated');
  assert.equal(planDialogueRound('dlg_missing'), null);

  // pickDistractors respects symmetric TOO_ALIKE pairs and avoids duplicates.
  const distractors = pickDistractors('c1_si', ['c1_si', 'c1_no', 'c1_hola', 'c1_hola', 'c1_adios'], 2, 7);
  assert.deepEqual(distractors.includes('c1_si'), false);
  assert.deepEqual(distractors.includes('c1_no'), false);
  assert.equal(distractors.length, 2);
});

test('readState and readPrefs defensively handle corruption and prototype pollution', () => {
  const corruptInputs = [
    null,
    undefined,
    42,
    true,
    [],
    '{bad json',
    JSON.stringify({ v: 2, track: 'child', cards: {} }),
    JSON.stringify({ v: '1', track: 'child', cards: {} }),
    '{"v":1,"track":"child","cards":{"c2_rojo":{"box":2,"lastSeen":NaN}}}',
    '{"v":1,"track":"child","__proto__":{"polluted":true},"cards":{"constructor":{"box":5},"c1_hola":{"box":99},"c1_adios":{"box":-1},"c1_si":{"box":1.5},"c1_no":{"box":"3"},"c1_gracias":{"box":true},"a1_cafe_con_leche":{"box":4},"fake_id":{"box":5},"c2_rojo":{"box":2,"wins":9,"nextDue":-5,"hits":"2","misses":null,"missed":"yes"}},"unitsCompleted":["c1","c1","a1","bogus",123],"coins":999,"streak":50}',
  ];

  for (const input of corruptInputs) {
    const clean = readState(input, 'child');
    assert.equal(clean.v, 1);
    assert.equal(clean.track, 'child');
    assert.equal(clean.coins, undefined);
    assert.equal(clean.streak, undefined);
    assert.equal(({}).polluted, undefined);
  }

  const parsed = readState(
    {
      v: 1,
      track: 'child',
      cards: {
        constructor: { box: 5 },
        c1_hola: { box: 99 },
        c1_adios: { box: -1 },
        c1_si: { box: 1.5 },
        c1_no: { box: '3' },
        c1_gracias: { box: true },
        a1_cafe_con_leche: { box: 4 },
        fake_id: { box: 5 },
        c2_rojo: {
          box: 2,
          wins: 9,
          nextDue: -5,
          lastSeen: NaN,
          hits: Infinity,
          misses: null,
          missed: 'yes',
        },
      },
      unitsCompleted: ['c1', 'c1', 'a1', 'bogus', 123],
      coins: 999,
      streak: 50,
    },
    'child'
  );
  assert.deepEqual(Object.keys(parsed.cards), ['c2_rojo']);
  assert.deepEqual(parsed.cards.c2_rojo, {
    box: 2,
    wins: 1,
    nextDue: 0,
    lastSeen: 0,
    missed: false,
    hits: 0,
    misses: 0,
  });
  assert.deepEqual(parsed.unitsCompleted, ['c1']);

  const parsedJson = readState(corruptInputs[corruptInputs.length - 1], 'child');
  assert.deepEqual(Object.keys(parsedJson.cards), ['c2_rojo']);
  assert.deepEqual(parsedJson.unitsCompleted, ['c1']);

  const badPrefs = readPrefs({
    v: 1,
    lastDoor: 'alien',
    chimes: 'yes',
    micEnabled: 0,
    syllables: { child: 'no', adult: false },
    showEnglish: null,
    gems: 42,
  });
  assert.deepEqual(badPrefs, {
    v: 1,
    lastDoor: null,
    chimes: true,
    syllables: { child: true, adult: false },
    showEnglish: { child: false, adult: true },
    micEnabled: true,
  });
  assert.equal(readPrefs({ v: 99, chimes: false }).chimes, true);
});

test('cross-tab safe merge writes and in-memory fallback when storage throws', () => {
  const store = makeMemoryStorage();
  assert.equal(hasStorage(store), true);
  assert.equal(hasStorage(makeThrowingStorage()), false);

  let tabA = defaultState('child');
  tabA = recordAnswer(tabA, 'c1_hola', true).state;
  tabA = { ...tabA, visit: 3 };
  tabA = recordAnswer(tabA, 'c1_hola', true).state; // lastSeen 3, box 1, wins 1
  saveTrackState(tabA, { storage: store, now: 100 });

  // Tab B loaded earlier and learned a different card at visit 2.
  let tabB = defaultState('child');
  tabB = { ...tabB, visit: 2 };
  tabB = recordAnswer(tabB, 'c1_adios', true).state;
  tabB = recordAnswer(tabB, 'c1_hola', false).state; // Older visit 2 miss
  const merged = saveTrackState(tabB, { storage: store, now: 200 });

  assert.equal(merged.visit, 3);
  assert.equal(merged.cards.c1_hola.lastSeen, 3);
  assert.equal(merged.cards.c1_hola.wins, 1);
  assert.equal(merged.cards.c1_adios.box, 1);

  // Newer visit demotion in Tab B overrides older visit in storage.
  let tabBNewer = { ...tabB, visit: 5 };
  tabBNewer = recordAnswer(tabBNewer, 'c1_hola', false).state;
  const merged2 = saveTrackState(tabBNewer, { storage: store, now: 300 });
  assert.equal(merged2.cards.c1_hola.lastSeen, 5);
  assert.equal(merged2.cards.c1_hola.missed, true);

  // Explicit replace resets cleanly.
  const reset = saveTrackState(defaultState('child'), { storage: store, replace: true, now: 400 });
  assert.equal(Object.keys(reset.cards).length, 0);
  assert.equal(loadTrackState('child', store).visit, 0);

  // Throwing storage falls back cleanly to memory.
  const broken = makeThrowingStorage();
  let memState = recordAnswer(defaultState('adult'), 'a1_cafe_con_leche', true).state;
  saveTrackState(memState, { storage: broken, replace: true, now: 500 });
  assert.equal(loadTrackState('adult', broken).cards.a1_cafe_con_leche.box, 1);

  const prefs = { ...defaultPrefs(), lastDoor: 'adult', chimes: false };
  savePrefs(prefs, { storage: broken });
  assert.equal(loadPrefs(broken).chimes, false);
  assert.equal(loadPrefs(broken).lastDoor, 'adult');
});

test('LATTE1. UTF-8 backup round-trip and strict invalid payload rejection', () => {
  let child = defaultState('child');
  child = recordAnswer(child, 'c1_hola', true).state;
  child = finishVisit(child, 'c1');

  let adult = defaultState('adult');
  adult = recordAnswer(adult, 'a1_cafe_con_leche', true).state;
  adult = finishVisit(adult, 'a1');

  const prefs = { ...defaultPrefs(), lastDoor: 'adult', chimes: false };
  const code = encodeBackup(child, adult, prefs);
  assert.equal(code.startsWith(BACKUP_PREFIX), true);
  assertNoRewardKeys(JSON.parse(atob(code.slice(BACKUP_PREFIX.length))), 'backup-json');

  const decoded = decodeBackup(code);
  assert.equal(decoded.ok, true);
  assert.deepEqual(decoded.child, child);
  assert.deepEqual(decoded.adult, adult);
  assert.deepEqual(decoded.prefs, prefs);

  // Also accept valid pure base64url form (without + / =).
  const rawB64 = code.slice(BACKUP_PREFIX.length);
  const urlB64 = rawB64.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
  assert.equal(decodeBackup(BACKUP_PREFIX + urlB64).ok, true);

  const encodeJson = (str) => BACKUP_PREFIX + btoa(unescape(encodeURIComponent(str)));
  const validObj = { v: 1, child, adult, prefs };

  const invalidCodes = [
    null,
    undefined,
    12345,
    '',
    'WRONG.abc',
    BACKUP_PREFIX,
    BACKUP_PREFIX + 'abcde', // len % 4 === 1
    BACKUP_PREFIX + 'ab+c-def', // mixed standard + base64url
    BACKUP_PREFIX + 'ab/c_def', // mixed standard + base64url
    BACKUP_PREFIX + 'YWJj===', // bad padding
    BACKUP_PREFIX + 'YWJj=', // invalid std padding
    BACKUP_PREFIX + 'YWJj\nZA==', // internal whitespace
    BACKUP_PREFIX + 'AB==', // non-zero canonical padding bits
    BACKUP_PREFIX + btoa(String.fromCharCode(0xff, 0xfe, 0xfd)), // invalid UTF-8
    encodeJson('{"v":1,"bad":NaN}'),
    encodeJson('{"v":1,"bad":Infinity}'),
    encodeJson(JSON.stringify({ ...validObj, v: 2 })),
    encodeJson(JSON.stringify({ ...validObj, child: { ...child, track: 'adult' } })),
    encodeJson(JSON.stringify({ ...validObj, child: { ...child, visit: '1' } })),
    encodeJson(
      JSON.stringify({
        ...validObj,
        child: { ...child, cards: { c1_hola: { box: 6 } } },
      })
    ),
    encodeJson(
      JSON.stringify({
        ...validObj,
        prefs: { ...prefs, chimes: 'true' },
      })
    ),
    encodeJson(
      '{"v":1,"child":{"v":1,"track":"child","visit":0,"cards":{},"unitsCompleted":[],"__proto__":{"x":1}},"adult":{"v":1,"track":"adult","visit":0,"cards":{},"unitsCompleted":[]},"prefs":{"v":1,"lastDoor":null}}'
    ),
  ];

  // Add an actual NFD string payload case.
  const nfdBytes = new TextEncoder().encode(
    JSON.stringify({ ...validObj, child: { ...child, unitsCompleted: ['e\u0301'] } })
  );
  let nfdBin = '';
  for (const b of nfdBytes) nfdBin += String.fromCharCode(b);
  invalidCodes.push(BACKUP_PREFIX + btoa(nfdBin));

  for (const bad of invalidCodes) {
    const res = decodeBackup(bad);
    assert.equal(res.ok, false, `Should reject invalid backup: ${String(bad).slice(0, 40)}`);
    assert.equal(typeof res.error === 'string' && res.error.length > 0, true);
    assert.equal(res.error.includes('\u2014'), false);
  }
});

test('audio.js: Node-safe status, manifest validation, es-ES voice cascade, slow mode, stale cancel, SFX mute', async () => {
  // Default Node environment without globals.
  assert.equal(typeof getAudioStatus().manifestLoaded, 'boolean');

  // 1. Handles 404, empty, malformed JSON cleanly.
  await withPatchedGlobals(
    { fetch: async () => ({ ok: false, status: 404, text: async () => '' }) },
    async () => {
      const st = await initAudio({ clearCache: true });
      assert.equal(st.manifestLoaded, false);
      assert.equal(st.mp3Count, 0);
      assert.equal(getClipSource('c1_hola'), 'speech');
    }
  );
  await withPatchedGlobals(
    { fetch: async () => ({ ok: true, text: async () => '{bad json' }) },
    async () => {
      const st = await initAudio({ clearCache: true });
      assert.equal(st.manifestLoaded, false);
    }
  );

  // 2. Rejects leading-slash and .. paths while accepting valid relative URLs.
  await withPatchedGlobals(
    {
      fetch: async () => ({
        ok: true,
        text: async () =>
          JSON.stringify({
            version: 1,
            clips: {
              ok_clip: { audioUrl: 'audio/ok.mp3', slowUrl: 'audio/ok_slow.mp3', text: 'hola' },
              bad_abs: { audioUrl: '/audio/bad.mp3', text: 'hola' },
              bad_trav: { audioUrl: '../audio/bad.mp3', text: 'hola' },
            },
          }),
      }),
    },
    async () => {
      const st = await initAudio({ clearCache: true });
      assert.equal(st.manifestLoaded, true);
      assert.equal(st.mp3Count, 1);
      assert.equal(getClipSource('ok_clip'), 'mp3');
      assert.equal(getClipSource('bad_abs'), 'speech');
      assert.equal(getClipSource('bad_trav'), 'speech');
    }
  );

  // 3. Web Speech fallback cascade: es-ES -> es-MX -> es-419 -> es-US -> es.
  const cascadeCases = [
    [['en-US', 'es-US', 'es-419', 'es-MX', 'es-ES'], 'es-ES'],
    [['en-US', 'es-US', 'es-419', 'es-MX'], 'es-MX'],
    [['en-US', 'es-US', 'es-419'], 'es-419'],
    [['en-US', 'es-US'], 'es-US'],
    [['en-US', 'es'], 'es'],
  ];

  for (const [langs, expected] of cascadeCases) {
    const spoken = [];
    const mockSynth = {
      getVoices: () => langs.map((lang) => ({ lang, name: `Voice-${lang}` })),
      speak: (u) => {
        spoken.push(u);
        u.onstart?.();
        setTimeout(() => u.onend?.(), 5);
      },
      cancel: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
    };
    class MockUtterance {
      constructor(text) {
        this.text = text;
        this.lang = '';
        this.rate = 1;
        this.voice = null;
      }
    }
    await withPatchedGlobals(
      {
        speechSynthesis: mockSynth,
        SpeechSynthesisUtterance: MockUtterance,
        fetch: async () => ({ ok: false, status: 404, text: async () => '' }),
      },
      async () => {
        await initAudio({ clearCache: true });
        const handle = playClip('missing', { text: 'zumo', slow: true });
        assert.equal(handle.source, 'speech');
        await handle.done;
        assert.equal(spoken.length, 1);
        assert.equal(spoken[0].lang, expected);
        assert.equal(spoken[0].rate, 0.72);
      }
    );
  }

  // 4. Async voiceschanged wait & normal speech rate (0.95) & stale cancel.
  {
    let voices = [];
    const listeners = new Set();
    const spoken = [];
    let cancelled = 0;
    const mockSynth = {
      getVoices: () => voices,
      speak: (u) => {
        spoken.push(u);
        u.onstart?.();
      },
      cancel: () => {
        cancelled += 1;
      },
      addEventListener: (evt, cb) => {
        if (evt === 'voiceschanged') listeners.add(cb);
      },
      removeEventListener: (evt, cb) => {
        if (evt === 'voiceschanged') listeners.delete(cb);
      },
    };
    class MockUtterance {
      constructor(text) {
        this.text = text;
      }
    }
    await withPatchedGlobals(
      {
        speechSynthesis: mockSynth,
        SpeechSynthesisUtterance: MockUtterance,
        fetch: async () => ({ ok: false, status: 404, text: async () => '' }),
      },
      async () => {
        await initAudio({ clearCache: true });
        let staleStart = false;
        const first = playClip('m1', {
          text: 'uno',
          timeoutMs: 120,
          onStart: () => {
            staleStart = true;
          },
        });
        const second = playClip('m2', { text: 'dos', timeoutMs: 120 });
        setTimeout(() => {
          voices = [{ lang: 'es-ES', name: 'Spain' }];
          for (const cb of listeners) cb();
        }, 15);
        await Promise.all([first.done, second.done]);
        assert.equal(staleStart, false);
        assert.equal(spoken.length, 1);
        assert.equal(spoken[0].text, 'dos');
        assert.equal(spoken[0].rate, 0.95);
        assert.equal(spoken[0].lang, 'es-ES');
        assert.equal(cancelled >= 1, true);
      }
    );
  }

  // 5. MP3 slow mode preserves pitch at 0.75x when no slowUrl exists, and SFX mute guard.
  {
    let audioCreated = 0;
    let lastAudioEl = null;
    class MockAudio {
      constructor(src) {
        audioCreated += 1;
        this.src = src;
        this.playbackRate = 1;
        this.preservesPitch = false;
        lastAudioEl = this;
      }
      setAttribute() {}
      play() {
        this.onplay?.();
        setTimeout(() => this.onended?.(), 5);
        return Promise.resolve();
      }
      pause() {}
    }

    let ctxCreated = 0;
    let oscCreated = 0;
    class MockAudioContext {
      constructor() {
        ctxCreated += 1;
        this.state = 'running';
        this.currentTime = 0;
        this.destination = {};
      }
      resume() {
        return Promise.resolve();
      }
      createOscillator() {
        oscCreated += 1;
        return {
          type: '',
          frequency: { setValueAtTime() {}, exponentialRampToValueAtTime() {} },
          connect() {},
          start() {},
          stop() {},
        };
      }
      createGain() {
        return {
          gain: { setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} },
          connect() {},
        };
      }
    }

    await withPatchedGlobals(
      {
        Audio: MockAudio,
        AudioContext: MockAudioContext,
        fetch: async (url) => {
          if (String(url).includes('manifest.json')) {
            return {
              ok: true,
              text: async () =>
                JSON.stringify({
                  version: 1,
                  clips: { c1: { audioUrl: 'audio/c1.mp3', text: 'hola' } },
                }),
            };
          }
          return {
            ok: true,
            arrayBuffer: async () => new Uint8Array([1, 2, 3, 4]).buffer,
          };
        },
      },
      async () => {
        await initAudio({ clearCache: true });
        // Disabled SFX must create ZERO AudioContexts or oscillators.
        assert.equal(playSfx('chime', false), false);
        assert.equal(ctxCreated, 0);
        assert.equal(oscCreated, 0);

        // Slow MP3 without slowUrl uses 0.75x with preservesPitch = true.
        const handle = playClip('c1', { slow: true, text: 'hola' });
        assert.equal(handle.source, 'mp3');
        await handle.done;
        assert.equal(audioCreated >= 1, true);
        assert.equal(lastAudioEl.playbackRate, 0.75);
        assert.equal(lastAudioEl.preservesPitch, true);

        // Enabled SFX creates oscillators.
        for (const kind of ['tick', 'pop', 'chime', 'soft', 'complete']) {
          assert.equal(playSfx(kind, true), true);
        }
        assert.equal(oscCreated, 8);
        assert.equal(unlockAudio(), true);
        stopAudio();
      }
    );
  }

  // 6. Broken MP3 falls back seamlessly to Web Speech and fires onFallback('mp3_failed').
  {
    const spoken = [];
    const fallbacks = [];
    const mockSynth = {
      getVoices: () => [{ lang: 'es-ES', name: 'Spain' }],
      speak: (u) => {
        spoken.push(u);
        u.onstart?.();
        setTimeout(() => u.onend?.(), 5);
      },
      cancel: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
    };
    class MockUtterance {
      constructor(text) {
        this.text = text;
      }
    }
    await withPatchedGlobals(
      {
        speechSynthesis: mockSynth,
        SpeechSynthesisUtterance: MockUtterance,
        fetch: async (url) => {
          if (String(url).includes('manifest.json')) {
            return {
              ok: true,
              text: async () =>
                JSON.stringify({
                  version: 1,
                  clips: { broken: { audioUrl: 'audio/missing.mp3', text: 'vale' } },
                }),
            };
          }
          return { ok: false, status: 404, arrayBuffer: async () => new ArrayBuffer(0) };
        },
      },
      async () => {
        await initAudio({ clearCache: true });
        assert.equal(getClipSource('broken'), 'mp3');
        const h = playClip('broken', {
          text: 'vale',
          timeoutMs: 200,
          onFallback: (reason) => fallbacks.push(reason),
        });
        await h.done;
        assert.deepEqual(fallbacks, ['mp3_failed']);
        assert.equal(spoken.length, 1);
        assert.equal(spoken[0].text, 'vale');
        assert.equal(getClipSource('broken'), 'speech');
      }
    );
  }
});

test('record.js: local-only echo helper stops tracks, never uploads or writes storage', async () => {
  assert.equal(isMicSupported(), false);
  clearEcho();
  const emptyEcho = await playLastEcho();
  assert.equal(emptyEcho.played, false);

  let tracksStopped = 0;
  let fetchCalls = 0;
  let storageCalls = 0;
  const sessionTypes = [];
  const docListeners = new Map();
  let decodeCount = 0;

  class MockMediaRecorder {
    constructor() {
      this.state = 'inactive';
      this.mimeType = 'audio/webm';
    }
    start() {
      this.state = 'recording';
    }
    stop() {
      if (this.state === 'inactive') return;
      this.state = 'inactive';
      const chunk = new Blob([new Uint8Array([10, 20, 30, 40])], { type: 'audio/webm' });
      this.ondataavailable?.({ data: chunk });
      this.onstop?.();
    }
  }

  class MockAudioContext {
    constructor() {
      this.state = 'running';
      this.destination = {};
    }
    resume() {
      return Promise.resolve();
    }
    async decodeAudioData(buf) {
      decodeCount += 1;
      assert.equal(buf.byteLength, 4);
      return { decoded: true };
    }
    createBufferSource() {
      return {
        buffer: null,
        connect() {},
        disconnect() {},
        start() {
          setTimeout(() => this.onended?.(), 5);
        },
        stop() {},
      };
    }
  }

  const audioSession = {};
  Object.defineProperty(audioSession, 'type', {
    get: () => sessionTypes.at(-1) ?? 'auto',
    set: (v) => sessionTypes.push(v),
  });

  await withPatchedGlobals(
    {
      MediaRecorder: MockMediaRecorder,
      AudioContext: MockAudioContext,
      fetch: async () => {
        fetchCalls += 1;
        throw new Error('record.js must never fetch');
      },
      localStorage: {
        getItem: () => {
          storageCalls += 1;
          return null;
        },
        setItem: () => {
          storageCalls += 1;
        },
      },
      sessionStorage: {
        getItem: () => {
          storageCalls += 1;
          return null;
        },
        setItem: () => {
          storageCalls += 1;
        },
      },
      document: {
        visibilityState: 'visible',
        addEventListener: (evt, cb) => docListeners.set(evt, cb),
        removeEventListener: (evt) => docListeners.delete(evt),
      },
      navigator: {
        audioSession,
        mediaDevices: {
          getUserMedia: async () => ({
            getTracks: () => [
              {
                stop: () => {
                  tracksStopped += 1;
                },
              },
            ],
          }),
        },
      },
    },
    async () => {
      assert.equal(isMicSupported(), true);
      let started = false;
      const rec = startRecording({
        maxMs: 500,
        onStart: () => {
          started = true;
        },
      });
      await new Promise((r) => setTimeout(r, 10));
      assert.equal(started, true);
      assert.equal(sessionTypes[0], 'play-and-record');

      // Auto-stop on visibilitychange hidden.
      globalThis.document.visibilityState = 'hidden';
      docListeners.get('visibilitychange')?.();
      const result = await rec.done;
      assert.equal(result.hasEcho, true);
      assert.equal(tracksStopped >= 1, true);
      assert.equal(sessionTypes.at(-1), 'playback');

      // Replay twice to prove buffer copy prevents ArrayBuffer detachment.
      const echo1 = await playLastEcho();
      assert.equal(echo1.played, true);
      await echo1.done;
      const echo2 = await playLastEcho();
      assert.equal(echo2.played, true);
      await echo2.done;
      assert.equal(decodeCount, 2);

      clearEcho();
      assert.equal((await playLastEcho()).played, false);

      // Verify maxMs auto-stop releases tracks cleanly.
      globalThis.document.visibilityState = 'visible';
      const timedRec = startRecording({ maxMs: 200 });
      const timedResult = await timedRec.done;
      assert.equal(timedResult.reason, 'max_duration');
      assert.equal(timedResult.hasEcho, true);
      clearEcho();
      stopAll();
    }
  );

  assert.equal(fetchCalls, 0);
  assert.equal(storageCalls, 0);
});
