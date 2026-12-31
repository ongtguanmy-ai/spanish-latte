// Lesson 1 for someone who has never spoken Spanish: each word is heard and repeated before it is tested.
// Every word is an existing card, so its spelling, sound guide, picture and recording live in words.js only.
import { CARD_BY_ID } from './words.js';

const word = (id, note) => {
  const c = CARD_BY_ID[id];
  return Object.freeze({ id, es: c.es, phonetic: c.phonetic, en: c.en, artId: c.artId, note: note || c.noteEn });
};

export const LESSON1 = Object.freeze([
  word('c1_hola'),
  word('c1_gracias'),
  word('c1_por_favor'),
  word('c1_si', 'No is spelled the same as in English.'),
  word('a2_disculpa'),
  word('a2_hasta_luego', 'The everyday way to say bye in Spain.'),
]);

/** Two words at a time: hear and repeat both, pick their meanings, then say them from English. */
export function planLesson(words = LESSON1) {
  const steps = [];
  for (let i = 0; i < words.length; i += 2) {
    const pair = words.slice(i, i + 2);
    for (const w of pair) steps.push({ kind: 'listen', word: w }, { kind: 'repeat', word: w });
    for (const w of [...pair].reverse()) steps.push({ kind: 'recognise', word: w });
    for (const w of pair) steps.push({ kind: 'say', word: w });
  }
  return steps;
}

/** The right meaning plus two others, in an order that changes from step to step. */
export function meaningChoices(w, turn, words = LESSON1) {
  const others = words.filter((o) => o.id !== w.id);
  const picks = [others[turn % others.length], others[(turn + 2) % others.length]];
  picks.splice(turn % 3, 0, w);
  return picks;
}
