import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { CARD_BY_ID } from '../js/words.js';
import { LESSONS, planLesson, meaningChoices } from '../js/lesson.js';
import {
  defaultPrefs, defaultState, readState, saveTrackState, loadTrackState, recordAnswer, encodeBackup, decodeBackup,
} from '../js/session.js';

const root = new URL('../', import.meta.url);
const { clips } = JSON.parse(readFileSync(new URL('audio/manifest.json', root)));

test('ten lessons of six words, with no word taught twice', () => {
  assert.equal(LESSONS.length, 10);
  assert.ok(LESSONS.every((l) => l.words.length === 6));
  assert.equal(new Set(LESSONS.flatMap((l) => l.words.map((w) => w.id))).size, 60);
});

test('every lesson word has a normal and a slow recording of that word', () => {
  for (const w of LESSONS.flatMap((l) => l.words)) {
    assert.equal(clips[w.id].text, CARD_BY_ID[w.id].ttsText, w.id);
    for (const url of [clips[w.id].audioUrl, clips[w.id].slowUrl]) assert.ok(existsSync(new URL(url, root)), url);
  }
});

test('each word is heard and repeated before it is tested', () => {
  for (const { words } of LESSONS) {
    const steps = planLesson(words);
    assert.equal(steps.length, words.length * 4);
    for (const w of words) {
      assert.deepEqual(steps.filter((s) => s.word === w).map((s) => s.kind), ['listen', 'repeat', 'recognise', 'say'], w.id);
    }
  }
});

test('three different meanings are offered, one of them right', () => {
  for (const { words } of LESSONS) {
    planLesson(words).forEach((s, turn) => {
      const picks = meaningChoices(s.word, turn, words);
      assert.equal(new Set(picks.map((p) => p.en)).size, 3);
      assert.ok(picks.includes(s.word));
    });
  }
});

test('finishing the lesson survives saving, later practice and backup, and a reset clears it', () => {
  const map = new Map();
  const storage = { getItem: (k) => map.get(k) ?? null, setItem: (k, v) => map.set(k, v), removeItem: (k) => map.delete(k) };
  saveTrackState({ ...defaultState('adult'), lesson1: true }, { storage });
  const practised = recordAnswer(loadTrackState('adult', storage), 'a2_disculpa', true).state;
  assert.equal(practised.lesson1, true);
  saveTrackState(defaultState('adult'), { storage }); // another tab that has not seen the lesson
  saveTrackState({ ...defaultState('adult'), lesson10: true }, { storage });
  const saved = loadTrackState('adult', storage);
  assert.equal(saved.lesson1, true);
  const back = decodeBackup(encodeBackup(defaultState('child'), saved, defaultPrefs()));
  assert.ok(back.ok);
  assert.equal(back.adult.lesson1, true);
  assert.equal(back.adult.lesson10, true);
  assert.equal(back.adult.lesson2, undefined);
  saveTrackState(defaultState('adult'), { storage, replace: true });
  assert.equal(loadTrackState('adult', storage).lesson1, undefined);
  assert.equal(readState({ ...defaultState('adult'), lesson1: 'yes' }, 'adult').lesson1, undefined);
});
