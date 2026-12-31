// Short lessons for someone who has never spoken Spanish: each word is heard and repeated before it is tested.
// Every word is an existing card, so its spelling, sound guide, picture and recording live in words.js only.
import { CARD_BY_ID } from './words.js';

/** An id, or [id, changes] where a lesson needs a clearer note or meaning than the card has. */
const word = (entry) => {
  const [id, changes] = [entry].flat();
  const c = CARD_BY_ID[id];
  return Object.freeze({ id, es: c.es, phonetic: c.phonetic, en: c.en, artId: c.artId, note: c.noteEn, ...changes });
};

/** Once lesson n is finished, `lesson<n>: true` is saved with the adult progress. */
export const LESSONS = Object.freeze([
  ['First words', 'New to Spanish? Six first words.', [
    'c1_hola', 'c1_gracias', 'c1_por_favor',
    ['c1_si', { note: 'No is spelled the same as in English.' }],
    'a2_disculpa',
    ['a2_hasta_luego', { note: 'The everyday way to say bye in Spain.' }],
  ]],
  ['Getting unstuck', 'Six phrases for when you get stuck.', [
    'a3_no_entiendo', 'a3_mas_despacio', 'a3_puede_repetir', 'a3_como_se_dice', 'a3_necesito_ayuda', 'a3_un_momento',
  ]],
  ['Meeting people', 'Six phrases for meeting someone new.', [
    'a2_hola_como_estas', 'a2_muy_bien_gracias', 'a2_me_llamo', 'a2_mucho_gusto', 'a2_de_donde_eres', 'a2_hasta_manana',
  ]],
  ['Coffee', 'Six phrases for the café.', [
    'a1_cafe_con_leche', 'a1_con_hielo', 'a1_sin_azucar', 'a1_para_llevar', 'a1_cuanto_cuesta', 'a1_la_cuenta',
  ]],
  ['Quick answers', 'Six quick things to say back.', [
    'c1_buenos_dias', 'a3_esta_bien', 'a3_claro_que_si',
    ['a2_perdon', { en: 'sorry, pardon me', note: 'A quick sorry, such as when you bump into someone.' }],
    ['a3_lo_siento', { note: 'A fuller sorry, for a mistake or sad news.' }],
    'a2_que_buen_dia',
  ]],
  ['Finding your way', 'Six phrases for getting around.', [
    'a5_la_estacion', 'a3_donde_esta_el_bano', 'a5_a_la_derecha', 'a5_a_la_izquierda', 'a5_todo_recto', 'a5_esta_cerca',
  ]],
  ['Shopping', 'Six phrases for the shops.', [
    'a4_quisiera_comprar_esto', 'a4_tiene_mas_grande', 'a4_aceptan_tarjeta', 'a4_en_efectivo', 'a4_a_que_hora_abre', 'a4_hoy',
  ]],
  ['Travel', 'Six words and phrases for a trip.', [
    'a5_el_aeropuerto', 'a5_el_autobus', 'a5_el_mapa', 'a5_tengo_una_reserva', 'a5_el_medico', 'a4_manana',
  ]],
  ['Numbers 1 to 6', 'Count from one to six.', ['c5_uno', 'c5_dos', 'c5_tres', 'c5_cuatro', 'c5_cinco', 'c5_seis']],
  ['More numbers', 'Seven to ten, twenty and fifty.', [
    'c5_siete', 'c5_ocho', 'c5_nueve', 'c5_diez', 'a4_veinte', 'a4_cincuenta',
  ]],
].map(([title, blurb, ids], i) => Object.freeze({
  n: i + 1,
  flag: `lesson${i + 1}`,
  route: i ? `lesson${i + 1}` : 'start', // #/adult/<route>
  title,
  blurb,
  words: Object.freeze(ids.map(word)),
})));

/** The finished-lesson flags found in any of the given saved states. */
export const lessonFlags = (...states) => Object.fromEntries(
  LESSONS.filter((l) => states.some((s) => s[l.flag] === true)).map((l) => [l.flag, true]));

/** Two words at a time: hear and repeat both, pick their meanings, then say them from English. */
export function planLesson(words) {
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
export function meaningChoices(w, turn, words) {
  const others = words.filter((o) => o.id !== w.id);
  const picks = [others[turn % others.length], others[(turn + 2) % others.length]];
  picks.splice(turn % 3, 0, w);
  return picks;
}
