// Every drawing, recording and icon the app refers to must exist and match the lesson text.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { CARDS, UNITS, PHRASES, DIALOGUES, MINIMAL_PAIRS } from '../js/words.js';
import { listKnownArtIds, renderArt } from '../js/art.js';

const root = new URL('../', import.meta.url);
const read = (p) => readFileSync(new URL(p, root), 'utf8');
const onDisk = (p) => existsSync(new URL(p, root));

test('every card, unit, phrase and dialogue scene has its own drawing', () => {
  const known = new Set(listKnownArtIds());
  const wanted = [
    ...CARDS.map((c) => c.artId), ...UNITS.map((u) => u.iconId),
    ...PHRASES.map((p) => p.artId), ...DIALOGUES.map((d) => d.sceneArtId), 'logo_latte', 'unit_sound',
  ];
  assert.deepEqual(wanted.filter((id) => !known.has(id)), []);
});

test('number drawings show exactly 1 to 10 dots', () => {
  for (let n = 1; n <= 10; n += 1) {
    assert.equal((renderArt(`count_${n}`).match(/class="count-dot"/g) || []).length, n);
  }
});

test('every spoken line has a normal and a slow recording of the same text', () => {
  const { clips } = JSON.parse(read('audio/manifest.json'));
  const lines = new Map();
  const add = (id, text) => lines.set(id, text.normalize('NFC'));
  CARDS.forEach((c) => add(c.id, c.carrierText || c.ttsText || c.es));
  MINIMAL_PAIRS.forEach((m) => { add(m.audioIdA, m.a); add(m.audioIdB, m.b); });
  PHRASES.forEach((p) => add(p.audioId, p.es));
  DIALOGUES.forEach((d) => d.turns.forEach((t) => {
    add(t.audioId, t.promptEs);
    t.choices.forEach((c) => { add(c.audioId, c.textEs); if (c.replyEs) add(c.replyAudioId, c.replyEs); });
  }));
  assert.deepEqual(Object.keys(clips).sort(), [...lines.keys()].sort());
  const used = new Set(['manifest.json']);
  for (const [id, text] of lines) {
    assert.equal(clips[id].text, text, id);
    for (const url of [clips[id].audioUrl, clips[id].slowUrl]) {
      assert.match(url, /^audio\/[\w-]+\.mp3$/);
      assert.ok(onDisk(url) && statSync(new URL(url, root)).size > 1000, url);
      used.add(url.slice('audio/'.length));
    }
  }
  assert.deepEqual(readdirSync(new URL('audio/', root)).filter((f) => !f.startsWith('.') && !used.has(f)), []);
});

test('app icons exist and use relative paths', () => {
  const { icons, start_url: start } = JSON.parse(read('manifest.webmanifest'));
  assert.ok(!start.startsWith('/'));
  for (const { src } of icons) assert.ok(!src.startsWith('/') && onDisk(src), src);
});
