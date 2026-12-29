// Spanish Latte curriculum data (pure ES module, zero DOM).
// Target Spanish: Spain Spanish / Castilian (es-ES, distinción, yeísmo, vosotros).
// UI copy: British English (en-GB), zero em-dashes.

function deepFreeze(value) {
  if (value && typeof value === 'object' && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const key of Reflect.ownKeys(value)) {
      deepFreeze(value[key]);
    }
  }
  return value;
}

function toNullProtoMap(items) {
  const map = Object.create(null);
  for (const item of items) {
    map[item.id] = item;
  }
  return map;
}

export const LOCALE = 'es-ES';
export const TRACKS = deepFreeze(['child', 'adult']);

/**
 * Normalise and strip punctuation, spaces, and a leading article (el/la/un/una)
 * so tests can assert stripForSyllableCheck(card.es) === stripForSyllableCheck(card.syllables.join('')).
 */
export function stripForSyllableCheck(str) {
  return String(str ?? '')
    .normalize('NFC')
    .toLowerCase()
    .replace(/[¿¡.,!?;:…"'()«»_\-\u2013\u2014]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/^(?:el|la|un|una)\s+/, '')
    .replace(/\s+/g, '');
}

export const UNITS = deepFreeze([
  {"id": "c1", "track": "child", "order": 1, "titleEn": "Hello & Feelings", "titleEs": "¡Hola y emociones!", "iconId": "unit_c1", "subtitle": "Friendly greetings and everyday feelings", "dialogueId": "dlg_c1", "patternNoteIds": ["accent_beat"], "cardIds": ["c1_hola", "c1_adios", "c1_buenos_dias", "c1_buenas_noches", "c1_por_favor", "c1_gracias", "c1_si", "c1_no", "c1_estoy_feliz", "c1_tengo_sueno"]},
  {"id": "c2", "track": "child", "order": 2, "titleEn": "Colours & Rainbow", "titleEs": "Colores", "iconId": "unit_c2", "subtitle": "Bright paint splashes and everyday colours", "dialogueId": null, "patternNoteIds": [], "cardIds": ["c2_rojo", "c2_azul", "c2_amarillo", "c2_verde", "c2_naranja", "c2_morado", "c2_rosa", "c2_marron", "c2_blanco", "c2_negro"]},
  {"id": "c3", "track": "child", "order": 3, "titleEn": "Animals at the Zoo", "titleEs": "En el zoológico", "iconId": "unit_c3", "subtitle": "Friendly animals with blue el and rose la cues", "dialogueId": "dlg_c3", "patternNoteIds": ["gender_o_a"], "cardIds": ["c3_el_perro", "c3_el_gato", "c3_el_leon", "c3_el_oso", "c3_el_pajaro", "c3_el_pez", "c3_la_rana", "c3_el_mono", "c3_el_delfin", "c3_el_pinguino"]},
  {"id": "c4", "track": "child", "order": 4, "titleEn": "Yummy Fruit & Snacks", "titleEs": "Comida rica", "iconId": "unit_c4", "subtitle": "Kitchen favourites and saying what you like", "dialogueId": "dlg_c4", "patternNoteIds": ["gender_o_a"], "cardIds": ["c4_la_manzana", "c4_el_platano", "c4_la_pina", "c4_la_fresa", "c4_el_pan", "c4_la_leche", "c4_el_agua", "c4_el_queso", "c4_el_helado", "c4_me_gusta_el_helado"]},
  {"id": "c5", "track": "child", "order": 5, "titleEn": "Count to Ten & Family", "titleEs": "Números y familia", "iconId": "unit_c5", "subtitle": "Exact finger counts and cosy family portraits", "dialogueId": null, "patternNoteIds": ["accent_beat"], "cardIds": ["c5_uno", "c5_dos", "c5_tres", "c5_cuatro", "c5_cinco", "c5_seis", "c5_siete", "c5_ocho", "c5_nueve", "c5_diez", "c5_la_mama", "c5_el_papa", "c5_el_hermano", "c5_la_hermana", "c5_la_abuela", "c5_el_abuelo"]},
  {"id": "c6", "track": "child", "order": 6, "titleEn": "Body, Nature & Move", "titleEs": "Mi cuerpo y el mundo", "iconId": "unit_c6", "subtitle": "Point, tap, spot the sky, and get moving", "dialogueId": null, "patternNoteIds": ["gender_o_a"], "cardIds": ["c6_la_mano", "c6_el_pie", "c6_el_ojo", "c6_la_boca", "c6_el_sol", "c6_la_luna", "c6_la_estrella", "c6_el_arbol", "c6_la_flor", "c6_vamos"]},
  {"id": "a1", "track": "adult", "order": 1, "titleEn": "Café & Spanish Latte", "titleEs": "En el café", "iconId": "unit_a1", "subtitle": "Order coffee, milk, ice, sweetness, and the bill", "dialogueId": "dlg_a1", "patternNoteIds": ["gender_o_a", "accent_beat"], "cardIds": ["a1_cafe_con_leche", "a1_leche_condensada", "a1_con_hielo", "a1_caliente", "a1_sin_azucar", "a1_un_poco_de_canela", "a1_para_llevar", "a1_para_tomar_aqui", "a1_cuanto_cuesta", "a1_la_cuenta"]},
  {"id": "a2", "track": "adult", "order": 2, "titleEn": "Greetings & Small Talk", "titleEs": "Saludos", "iconId": "unit_a2", "subtitle": "Warm openings, polite checks, and introductions", "dialogueId": "dlg_a2", "patternNoteIds": ["accent_beat"], "cardIds": ["a2_hola_como_estas", "a2_muy_bien_gracias", "a2_mucho_gusto", "a2_me_llamo", "a2_de_donde_eres", "a2_hasta_manana", "a2_hasta_luego", "a2_disculpa", "a2_perdon", "a2_que_buen_dia"]},
  {"id": "a3", "track": "adult", "order": 3, "titleEn": "Everyday Survival Chunks", "titleEs": "Frases clave", "iconId": "unit_a3", "subtitle": "Relaxed lifesaver phrases when speech gets fast", "dialogueId": "dlg_a3", "patternNoteIds": ["accent_beat"], "cardIds": ["a3_no_entiendo", "a3_mas_despacio", "a3_puede_repetir", "a3_como_se_dice", "a3_donde_esta_el_bano", "a3_necesito_ayuda", "a3_un_momento", "a3_esta_bien", "a3_lo_siento", "a3_claro_que_si"]},
  {"id": "a4", "track": "adult", "order": 4, "titleEn": "Numbers, Time & Shopping", "titleEs": "Compras y hora", "iconId": "unit_a4", "subtitle": "Prices, opening hours, days, and paying", "dialogueId": null, "patternNoteIds": [], "cardIds": ["a4_veinte", "a4_cincuenta", "a4_cien", "a4_a_que_hora_abre", "a4_hoy", "a4_manana", "a4_aceptan_tarjeta", "a4_en_efectivo", "a4_tiene_mas_grande", "a4_quisiera_comprar_esto"]},
  {"id": "a5", "track": "adult", "order": 5, "titleEn": "Getting Around & Travel", "titleEs": "Por la ciudad", "iconId": "unit_a5", "subtitle": "Directions, transport, bookings, and help", "dialogueId": null, "patternNoteIds": ["cognate_cion", "gender_o_a"], "cardIds": ["a5_la_estacion", "a5_el_aeropuerto", "a5_el_autobus", "a5_el_mapa", "a5_a_la_derecha", "a5_a_la_izquierda", "a5_todo_recto", "a5_esta_cerca", "a5_tengo_una_reserva", "a5_el_medico"]},
  {"id": "a6", "track": "adult", "order": 6, "titleEn": "Instant Patterns & Cognates", "titleEs": "Patrones mágicos", "iconId": "unit_a6", "subtitle": "Power verb starters and instant word shortcuts", "dialogueId": null, "patternNoteIds": ["verb_tiles", "cognate_cion", "cognate_dad", "cognate_mente", "cognate_al", "gender_o_a", "accent_beat"], "cardIds": ["a6_quiero", "a6_tengo", "a6_voy_a", "a6_puedo", "a6_la_nacion", "a6_la_ciudad", "a6_la_musica", "a6_el_telefono", "a6_el_problema", "a6_perfectamente"]},
]);

export const UNIT_BY_ID = deepFreeze(toNullProtoMap(UNITS));

export const CARDS = deepFreeze([
  {"id": "c1_hola", "track": "child", "unitId": "c1", "kind": "word", "es": "¡Hola!", "article": "", "gender": null, "syllables": ["ho", "la"], "stress": [0], "phonetic": "OH-lah", "en": "hello", "ttsText": "¡Hola!", "carrierText": null, "artId": "hola", "voice": "child", "noteEn": "The h is always silent in Spanish, so say OH-lah.", "countValue": null},
  {"id": "c1_adios", "track": "child", "unitId": "c1", "kind": "word", "es": "¡Adiós!", "article": "", "gender": null, "syllables": ["a", "diós"], "stress": [1], "phonetic": "ah-DYOHS", "en": "goodbye", "ttsText": "¡Adiós!", "carrierText": null, "artId": "adios", "voice": "child", "noteEn": "The beat mark on -diós puts the stress on the last beat.", "countValue": null},
  {"id": "c1_buenos_dias", "track": "child", "unitId": "c1", "kind": "phrase", "es": "Buenos días", "article": "", "gender": null, "syllables": ["bue", "nos", "dí", "as"], "stress": [0, 2], "phonetic": "BWEH-nohs DEE-ahs", "en": "good morning", "ttsText": "Buenos días", "carrierText": null, "artId": "buenos_dias", "voice": "child", "noteEn": "Día ends in -a yet is masculine (el día), so we say buenos días.", "countValue": null},
  {"id": "c1_buenas_noches", "track": "child", "unitId": "c1", "kind": "phrase", "es": "Buenas noches", "article": "", "gender": null, "syllables": ["bue", "nas", "no", "ches"], "stress": [0, 2], "phonetic": "BWEH-nahs NOH-chehs", "en": "good night", "ttsText": "Buenas noches", "carrierText": null, "artId": "buenas_noches", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c1_por_favor", "track": "child", "unitId": "c1", "kind": "phrase", "es": "Por favor", "article": "", "gender": null, "syllables": ["por", "fa", "vor"], "stress": [2], "phonetic": "pohr fah-BOHR", "en": "please", "ttsText": "Por favor", "carrierText": null, "artId": "por_favor", "voice": "child", "noteEn": "In Spanish, b and v share the same soft b sound: pohr fah-BOHR.", "countValue": null},
  {"id": "c1_gracias", "track": "child", "unitId": "c1", "kind": "word", "es": "Gracias", "article": "", "gender": null, "syllables": ["gra", "cias"], "stress": [0], "phonetic": "GRAH-thyahs", "en": "thank you", "ttsText": "Gracias", "carrierText": null, "artId": "gracias", "voice": "child", "noteEn": "In Spain, c before i or e sounds like a soft th (as in think): GRAH-thyahs.", "countValue": null},
  {"id": "c1_si", "track": "child", "unitId": "c1", "kind": "word", "es": "¡Sí!", "article": "", "gender": null, "syllables": ["sí"], "stress": [0], "phonetic": "see", "en": "yes", "ttsText": "¡Sí!", "carrierText": null, "artId": "si", "voice": "child", "noteEn": "With the beat mark, sí means yes. Without it, si means if.", "countValue": null},
  {"id": "c1_no", "track": "child", "unitId": "c1", "kind": "word", "es": "No", "article": "", "gender": null, "syllables": ["no"], "stress": [0], "phonetic": "noh", "en": "no", "ttsText": "No", "carrierText": null, "artId": "no", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c1_estoy_feliz", "track": "child", "unitId": "c1", "kind": "phrase", "es": "Estoy feliz", "article": "", "gender": null, "syllables": ["es", "toy", "fe", "liz"], "stress": [1, 3], "phonetic": "ehs-TOY feh-LEETH", "en": "I am happy", "ttsText": "Estoy feliz", "carrierText": null, "artId": "estoy_feliz", "voice": "child", "noteEn": "In Spain, z at the end sounds like a soft th (as in think).", "countValue": null},
  {"id": "c1_tengo_sueno", "track": "child", "unitId": "c1", "kind": "phrase", "es": "Tengo sueño", "article": "", "gender": null, "syllables": ["ten", "go", "sue", "ño"], "stress": [0, 2], "phonetic": "TEHN-goh SWEH-nyoh", "en": "I am sleepy", "ttsText": "Tengo sueño", "carrierText": null, "artId": "tengo_sueno", "voice": "child", "noteEn": "Literally \"I have sleepiness\". Spanish uses tengo for sleepy, hungry, and thirsty.", "countValue": null},
  {"id": "c2_rojo", "track": "child", "unitId": "c2", "kind": "word", "es": "rojo", "article": "", "gender": null, "syllables": ["ro", "jo"], "stress": [0], "phonetic": "RROH-khoh", "en": "red", "ttsText": "rojo", "carrierText": null, "artId": "color_rojo", "voice": "child", "noteEn": "In Spain, j sounds like a firmer breathy kh (like Scottish loch), and initial r rolls strongly.", "countValue": null},
  {"id": "c2_azul", "track": "child", "unitId": "c2", "kind": "word", "es": "azul", "article": "", "gender": null, "syllables": ["a", "zul"], "stress": [1], "phonetic": "ah-THOOL", "en": "blue", "ttsText": "azul", "carrierText": null, "artId": "color_azul", "voice": "child", "noteEn": "In Spain, z sounds like a soft th (as in think): ah-THOOL.", "countValue": null},
  {"id": "c2_amarillo", "track": "child", "unitId": "c2", "kind": "word", "es": "amarillo", "article": "", "gender": null, "syllables": ["a", "ma", "ri", "llo"], "stress": [2], "phonetic": "ah-mah-REE-yoh", "en": "yellow", "ttsText": "amarillo", "carrierText": null, "artId": "color_amarillo", "voice": "child", "noteEn": "Double ll sounds like a gentle English y in modern Spain.", "countValue": null},
  {"id": "c2_verde", "track": "child", "unitId": "c2", "kind": "word", "es": "verde", "article": "", "gender": null, "syllables": ["ver", "de"], "stress": [0], "phonetic": "BEHR-deh", "en": "green", "ttsText": "verde", "carrierText": null, "artId": "color_verde", "voice": "child", "noteEn": "Remember that v and b share the same soft b sound in Spanish: BEHR-deh.", "countValue": null},
  {"id": "c2_naranja", "track": "child", "unitId": "c2", "kind": "word", "es": "naranja", "article": "", "gender": null, "syllables": ["na", "ran", "ja"], "stress": [1], "phonetic": "nah-RAHN-khah", "en": "orange", "ttsText": "naranja", "carrierText": null, "artId": "color_naranja", "voice": "child", "noteEn": "Also means orange the fruit (la naranja).", "countValue": null},
  {"id": "c2_morado", "track": "child", "unitId": "c2", "kind": "word", "es": "morado", "article": "", "gender": null, "syllables": ["mo", "ra", "do"], "stress": [1], "phonetic": "moh-RAH-doh", "en": "purple", "ttsText": "morado", "carrierText": null, "artId": "color_morado", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c2_rosa", "track": "child", "unitId": "c2", "kind": "word", "es": "rosa", "article": "", "gender": null, "syllables": ["ro", "sa"], "stress": [0], "phonetic": "RROH-sah", "en": "pink", "ttsText": "rosa", "carrierText": null, "artId": "color_rosa", "voice": "child", "noteEn": "Also means rose the flower (la rosa). Initial r rolls strongly.", "countValue": null},
  {"id": "c2_marron", "track": "child", "unitId": "c2", "kind": "word", "es": "marrón", "article": "", "gender": null, "syllables": ["ma", "rrón"], "stress": [1], "phonetic": "mah-RROHN", "en": "brown", "ttsText": "marrón", "carrierText": null, "artId": "color_marron", "voice": "child", "noteEn": "Standard word for brown in Spain, with a strong rolled rr.", "countValue": null},
  {"id": "c2_blanco", "track": "child", "unitId": "c2", "kind": "word", "es": "blanco", "article": "", "gender": null, "syllables": ["blan", "co"], "stress": [0], "phonetic": "BLAHN-koh", "en": "white", "ttsText": "blanco", "carrierText": null, "artId": "color_blanco", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c2_negro", "track": "child", "unitId": "c2", "kind": "word", "es": "negro", "article": "", "gender": null, "syllables": ["ne", "gro"], "stress": [0], "phonetic": "NEH-groh", "en": "black", "ttsText": "negro", "carrierText": null, "artId": "color_negro", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c3_el_perro", "track": "child", "unitId": "c3", "kind": "word", "es": "el perro", "article": "el", "gender": "m", "syllables": ["pe", "rro"], "stress": [0], "phonetic": "ehl PEH-rroh", "en": "the dog", "ttsText": "el perro", "carrierText": null, "artId": "perro", "voice": "child", "noteEn": "Strong rolled rr! Compare with pero (but), which has one soft r.", "countValue": null},
  {"id": "c3_el_gato", "track": "child", "unitId": "c3", "kind": "word", "es": "el gato", "article": "el", "gender": "m", "syllables": ["ga", "to"], "stress": [0], "phonetic": "ehl GAH-toh", "en": "the cat", "ttsText": "el gato", "carrierText": null, "artId": "gato", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c3_el_leon", "track": "child", "unitId": "c3", "kind": "word", "es": "el león", "article": "el", "gender": "m", "syllables": ["le", "ón"], "stress": [1], "phonetic": "ehl leh-OHN", "en": "the lion", "ttsText": "el león", "carrierText": null, "artId": "leon", "voice": "child", "noteEn": "Two strong vowels split apart: le-ón.", "countValue": null},
  {"id": "c3_el_oso", "track": "child", "unitId": "c3", "kind": "word", "es": "el oso", "article": "el", "gender": "m", "syllables": ["o", "so"], "stress": [0], "phonetic": "ehl OH-soh", "en": "the bear", "ttsText": "el oso", "carrierText": null, "artId": "oso", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c3_el_pajaro", "track": "child", "unitId": "c3", "kind": "word", "es": "el pájaro", "article": "el", "gender": "m", "syllables": ["pá", "ja", "ro"], "stress": [0], "phonetic": "ehl PAH-khah-roh", "en": "the bird", "ttsText": "el pájaro", "carrierText": null, "artId": "pajaro", "voice": "child", "noteEn": "The beat mark on pá- pulls the stress to the first beat.", "countValue": null},
  {"id": "c3_el_pez", "track": "child", "unitId": "c3", "kind": "word", "es": "el pez", "article": "el", "gender": "m", "syllables": ["pez"], "stress": [0], "phonetic": "ehl pehth", "en": "the fish", "ttsText": "el pez", "carrierText": null, "artId": "pez", "voice": "child", "noteEn": "A swimming fish is el pez (soft th at the end in Spain); fish to eat is el pescado.", "countValue": null},
  {"id": "c3_la_rana", "track": "child", "unitId": "c3", "kind": "word", "es": "la rana", "article": "la", "gender": "f", "syllables": ["ra", "na"], "stress": [0], "phonetic": "lah RRAH-nah", "en": "the frog", "ttsText": "la rana", "carrierText": null, "artId": "rana", "voice": "child", "noteEn": "A single r at the very start of a word rolls strongly, just like rr.", "countValue": null},
  {"id": "c3_el_mono", "track": "child", "unitId": "c3", "kind": "word", "es": "el mono", "article": "el", "gender": "m", "syllables": ["mo", "no"], "stress": [0], "phonetic": "ehl MOH-noh", "en": "the monkey", "ttsText": "el mono", "carrierText": null, "artId": "mono", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c3_el_delfin", "track": "child", "unitId": "c3", "kind": "word", "es": "el delfín", "article": "el", "gender": "m", "syllables": ["del", "fín"], "stress": [1], "phonetic": "ehl dehl-FEEN", "en": "the dolphin", "ttsText": "el delfín", "carrierText": null, "artId": "delfin", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c3_el_pinguino", "track": "child", "unitId": "c3", "kind": "word", "es": "el pingüino", "article": "el", "gender": "m", "syllables": ["pin", "güi", "no"], "stress": [1], "phonetic": "ehl peen-GWEE-noh", "en": "the penguin", "ttsText": "el pingüino", "carrierText": null, "artId": "pinguino", "voice": "child", "noteEn": "The two dots on ü wake up the u sound: pin-GWEE-noh.", "countValue": null},
  {"id": "c4_la_manzana", "track": "child", "unitId": "c4", "kind": "word", "es": "la manzana", "article": "la", "gender": "f", "syllables": ["man", "za", "na"], "stress": [1], "phonetic": "lah mahn-THAH-nah", "en": "the apple", "ttsText": "la manzana", "carrierText": null, "artId": "manzana", "voice": "child", "noteEn": "In Spain, z sounds like soft th (as in think): mahn-THAH-nah.", "countValue": null},
  {"id": "c4_el_platano", "track": "child", "unitId": "c4", "kind": "word", "es": "el plátano", "article": "el", "gender": "m", "syllables": ["plá", "ta", "no"], "stress": [0], "phonetic": "ehl PLAH-tah-noh", "en": "the banana", "ttsText": "el plátano", "carrierText": null, "artId": "platano", "voice": "child", "noteEn": "Everyday word for banana in Spain.", "countValue": null},
  {"id": "c4_la_pina", "track": "child", "unitId": "c4", "kind": "word", "es": "la piña", "article": "la", "gender": "f", "syllables": ["pi", "ña"], "stress": [0], "phonetic": "lah PEE-nyah", "en": "the pineapple", "ttsText": "la piña", "carrierText": null, "artId": "pina", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c4_la_fresa", "track": "child", "unitId": "c4", "kind": "word", "es": "la fresa", "article": "la", "gender": "f", "syllables": ["fre", "sa"], "stress": [0], "phonetic": "lah FREH-sah", "en": "the strawberry", "ttsText": "la fresa", "carrierText": null, "artId": "fresa", "voice": "child", "noteEn": "Everyday word for strawberry in Spain.", "countValue": null},
  {"id": "c4_el_pan", "track": "child", "unitId": "c4", "kind": "word", "es": "el pan", "article": "el", "gender": "m", "syllables": ["pan"], "stress": [0], "phonetic": "ehl pahn", "en": "the bread", "ttsText": "el pan", "carrierText": null, "artId": "pan", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c4_la_leche", "track": "child", "unitId": "c4", "kind": "word", "es": "la leche", "article": "la", "gender": "f", "syllables": ["le", "che"], "stress": [0], "phonetic": "lah LEH-cheh", "en": "the milk", "ttsText": "la leche", "carrierText": null, "artId": "leche", "voice": "child", "noteEn": "ch always stays together as one sound.", "countValue": null},
  {"id": "c4_el_agua", "track": "child", "unitId": "c4", "kind": "word", "es": "el agua", "article": "el", "gender": "f", "syllables": ["a", "gua"], "stress": [0], "phonetic": "ehl AH-gwah", "en": "the water", "ttsText": "el agua", "carrierText": null, "artId": "agua", "voice": "child", "noteEn": "Uses el before stressed a- to sound smooth, yet agua is still feminine (el agua fría). For juice in Spain, say el zumo.", "countValue": null},
  {"id": "c4_el_queso", "track": "child", "unitId": "c4", "kind": "word", "es": "el queso", "article": "el", "gender": "m", "syllables": ["que", "so"], "stress": [0], "phonetic": "ehl KEH-soh", "en": "the cheese", "ttsText": "el queso", "carrierText": null, "artId": "queso", "voice": "child", "noteEn": "qu always makes a hard k sound; the u stays silent.", "countValue": null},
  {"id": "c4_el_helado", "track": "child", "unitId": "c4", "kind": "word", "es": "el helado", "article": "el", "gender": "m", "syllables": ["he", "la", "do"], "stress": [1], "phonetic": "ehl eh-LAH-doh", "en": "the ice cream", "ttsText": "el helado", "carrierText": null, "artId": "helado", "voice": "child", "noteEn": "Silent h at the start: say eh-LAH-doh.", "countValue": null},
  {"id": "c4_me_gusta_el_helado", "track": "child", "unitId": "c4", "kind": "phrase", "es": "Me gusta el helado", "article": "", "gender": null, "syllables": ["me", "gus", "ta", "el", "he", "la", "do"], "stress": [1, 5], "phonetic": "meh GOOS-tah ehl eh-LAH-doh", "en": "I like ice cream", "ttsText": "Me gusta el helado", "carrierText": null, "artId": "me_gusta_el_helado", "voice": "child", "noteEn": "Literally \"ice cream pleases me\". Swap el helado for el zumo (juice) or any snack you like.", "countValue": null},
  {"id": "c5_uno", "track": "child", "unitId": "c5", "kind": "word", "es": "uno", "article": "", "gender": null, "syllables": ["u", "no"], "stress": [0], "phonetic": "OO-noh", "en": "one", "ttsText": "uno", "carrierText": null, "artId": "count_1", "voice": "child", "noteEn": "Before a masculine noun, uno shortens to un (un perro).", "countValue": 1},
  {"id": "c5_dos", "track": "child", "unitId": "c5", "kind": "word", "es": "dos", "article": "", "gender": null, "syllables": ["dos"], "stress": [0], "phonetic": "dohs", "en": "two", "ttsText": "dos", "carrierText": null, "artId": "count_2", "voice": "child", "noteEn": null, "countValue": 2},
  {"id": "c5_tres", "track": "child", "unitId": "c5", "kind": "word", "es": "tres", "article": "", "gender": null, "syllables": ["tres"], "stress": [0], "phonetic": "trehs", "en": "three", "ttsText": "tres", "carrierText": null, "artId": "count_3", "voice": "child", "noteEn": null, "countValue": 3},
  {"id": "c5_cuatro", "track": "child", "unitId": "c5", "kind": "word", "es": "cuatro", "article": "", "gender": null, "syllables": ["cua", "tro"], "stress": [0], "phonetic": "KWAH-troh", "en": "four", "ttsText": "cuatro", "carrierText": null, "artId": "count_4", "voice": "child", "noteEn": null, "countValue": 4},
  {"id": "c5_cinco", "track": "child", "unitId": "c5", "kind": "word", "es": "cinco", "article": "", "gender": null, "syllables": ["cin", "co"], "stress": [0], "phonetic": "THEEN-koh", "en": "five", "ttsText": "cinco", "carrierText": null, "artId": "count_5", "voice": "child", "noteEn": "In Spain, c before i sounds like soft th: THEEN-koh.", "countValue": 5},
  {"id": "c5_seis", "track": "child", "unitId": "c5", "kind": "word", "es": "seis", "article": "", "gender": null, "syllables": ["seis"], "stress": [0], "phonetic": "seys", "en": "six", "ttsText": "seis", "carrierText": null, "artId": "count_6", "voice": "child", "noteEn": null, "countValue": 6},
  {"id": "c5_siete", "track": "child", "unitId": "c5", "kind": "word", "es": "siete", "article": "", "gender": null, "syllables": ["sie", "te"], "stress": [0], "phonetic": "SYEH-teh", "en": "seven", "ttsText": "siete", "carrierText": null, "artId": "count_7", "voice": "child", "noteEn": null, "countValue": 7},
  {"id": "c5_ocho", "track": "child", "unitId": "c5", "kind": "word", "es": "ocho", "article": "", "gender": null, "syllables": ["o", "cho"], "stress": [0], "phonetic": "OH-choh", "en": "eight", "ttsText": "ocho", "carrierText": null, "artId": "count_8", "voice": "child", "noteEn": null, "countValue": 8},
  {"id": "c5_nueve", "track": "child", "unitId": "c5", "kind": "word", "es": "nueve", "article": "", "gender": null, "syllables": ["nue", "ve"], "stress": [0], "phonetic": "NWEH-beh", "en": "nine", "ttsText": "nueve", "carrierText": null, "artId": "count_9", "voice": "child", "noteEn": null, "countValue": 9},
  {"id": "c5_diez", "track": "child", "unitId": "c5", "kind": "word", "es": "diez", "article": "", "gender": null, "syllables": ["diez"], "stress": [0], "phonetic": "dyehth", "en": "ten", "ttsText": "diez", "carrierText": null, "artId": "count_10", "voice": "child", "noteEn": "Final z sounds like soft th in Spain: dyehth.", "countValue": 10},
  {"id": "c5_la_mama", "track": "child", "unitId": "c5", "kind": "word", "es": "la mamá", "article": "la", "gender": "f", "syllables": ["ma", "má"], "stress": [1], "phonetic": "lah mah-MAH", "en": "mum", "ttsText": "la mamá", "carrierText": null, "artId": "mama", "voice": "child", "noteEn": "Beat mark on -má lifts the second syllable.", "countValue": null},
  {"id": "c5_el_papa", "track": "child", "unitId": "c5", "kind": "word", "es": "el papá", "article": "el", "gender": "m", "syllables": ["pa", "pá"], "stress": [1], "phonetic": "ehl pah-PAH", "en": "dad", "ttsText": "el papá", "carrierText": null, "artId": "papa", "voice": "child", "noteEn": "Always keep the beat mark: papá means dad. Potato in Spain is la patata.", "countValue": null},
  {"id": "c5_el_hermano", "track": "child", "unitId": "c5", "kind": "word", "es": "el hermano", "article": "el", "gender": "m", "syllables": ["her", "ma", "no"], "stress": [1], "phonetic": "ehl ehr-MAH-noh", "en": "the brother", "ttsText": "el hermano", "carrierText": null, "artId": "hermano", "voice": "child", "noteEn": "Silent h at the start: say ehr-MAH-noh.", "countValue": null},
  {"id": "c5_la_hermana", "track": "child", "unitId": "c5", "kind": "word", "es": "la hermana", "article": "la", "gender": "f", "syllables": ["her", "ma", "na"], "stress": [1], "phonetic": "lah ehr-MAH-nah", "en": "the sister", "ttsText": "la hermana", "carrierText": null, "artId": "hermana", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c5_la_abuela", "track": "child", "unitId": "c5", "kind": "word", "es": "la abuela", "article": "la", "gender": "f", "syllables": ["a", "bue", "la"], "stress": [1], "phonetic": "lah ah-BWEH-lah", "en": "the grandma", "ttsText": "la abuela", "carrierText": null, "artId": "abuela", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c5_el_abuelo", "track": "child", "unitId": "c5", "kind": "word", "es": "el abuelo", "article": "el", "gender": "m", "syllables": ["a", "bue", "lo"], "stress": [1], "phonetic": "ehl ah-BWEH-loh", "en": "the grandad", "ttsText": "el abuelo", "carrierText": null, "artId": "abuelo", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c6_la_mano", "track": "child", "unitId": "c6", "kind": "word", "es": "la mano", "article": "la", "gender": "f", "syllables": ["ma", "no"], "stress": [0], "phonetic": "lah MAH-noh", "en": "the hand", "ttsText": "la mano", "carrierText": null, "artId": "mano", "voice": "child", "noteEn": "Memorable exception: ends in -o, yet it is feminine (la mano).", "countValue": null},
  {"id": "c6_el_pie", "track": "child", "unitId": "c6", "kind": "word", "es": "el pie", "article": "el", "gender": "m", "syllables": ["pie"], "stress": [0], "phonetic": "ehl pyeh", "en": "the foot", "ttsText": "el pie", "carrierText": null, "artId": "pie", "voice": "child", "noteEn": "One smooth beat: pyeh. The i and e glide together.", "countValue": null},
  {"id": "c6_el_ojo", "track": "child", "unitId": "c6", "kind": "word", "es": "el ojo", "article": "el", "gender": "m", "syllables": ["o", "jo"], "stress": [0], "phonetic": "ehl OH-khoh", "en": "the eye", "ttsText": "el ojo", "carrierText": null, "artId": "ojo", "voice": "child", "noteEn": "In Spain, j sounds like a firmer breathy kh.", "countValue": null},
  {"id": "c6_la_boca", "track": "child", "unitId": "c6", "kind": "word", "es": "la boca", "article": "la", "gender": "f", "syllables": ["bo", "ca"], "stress": [0], "phonetic": "lah BOH-kah", "en": "the mouth", "ttsText": "la boca", "carrierText": null, "artId": "boca", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c6_el_sol", "track": "child", "unitId": "c6", "kind": "word", "es": "el sol", "article": "el", "gender": "m", "syllables": ["sol"], "stress": [0], "phonetic": "ehl sohl", "en": "the sun", "ttsText": "el sol", "carrierText": null, "artId": "sol", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c6_la_luna", "track": "child", "unitId": "c6", "kind": "word", "es": "la luna", "article": "la", "gender": "f", "syllables": ["lu", "na"], "stress": [0], "phonetic": "lah LOO-nah", "en": "the moon", "ttsText": "la luna", "carrierText": null, "artId": "luna", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c6_la_estrella", "track": "child", "unitId": "c6", "kind": "word", "es": "la estrella", "article": "la", "gender": "f", "syllables": ["es", "tre", "lla"], "stress": [1], "phonetic": "lah ehs-TREH-yah", "en": "the star", "ttsText": "la estrella", "carrierText": null, "artId": "estrella", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c6_el_arbol", "track": "child", "unitId": "c6", "kind": "word", "es": "el árbol", "article": "el", "gender": "m", "syllables": ["ár", "bol"], "stress": [0], "phonetic": "ehl AHR-bohl", "en": "the tree", "ttsText": "el árbol", "carrierText": null, "artId": "arbol", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c6_la_flor", "track": "child", "unitId": "c6", "kind": "word", "es": "la flor", "article": "la", "gender": "f", "syllables": ["flor"], "stress": [0], "phonetic": "lah flohr", "en": "the flower", "ttsText": "la flor", "carrierText": null, "artId": "flor", "voice": "child", "noteEn": null, "countValue": null},
  {"id": "c6_vamos", "track": "child", "unitId": "c6", "kind": "word", "es": "¡Vamos!", "article": "", "gender": null, "syllables": ["va", "mos"], "stress": [0], "phonetic": "BAH-mohs", "en": "let's go", "ttsText": "¡Vamos!", "carrierText": null, "artId": "vamos", "voice": "child", "noteEn": "Spanish v shares the soft b sound: BAH-mohs.", "countValue": null},
  {"id": "a1_cafe_con_leche", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "un café con leche", "article": "un", "gender": "m", "syllables": ["ca", "fé", "con", "le", "che"], "stress": [1, 3], "phonetic": "oon kah-FEH kohn LEH-cheh", "en": "a coffee with milk", "ttsText": "un café con leche", "carrierText": null, "artId": "cafe_con_leche", "voice": "adult", "noteEn": "Classic Spain café order! A smaller espresso with a splash of milk is un cortado.", "countValue": null},
  {"id": "a1_leche_condensada", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "la leche condensada", "article": "la", "gender": "f", "syllables": ["le", "che", "con", "den", "sa", "da"], "stress": [0, 4], "phonetic": "lah LEH-cheh kohn-dehn-SAH-dah", "en": "condensed milk", "ttsText": "la leche condensada", "carrierText": null, "artId": "leche_condensada", "voice": "adult", "noteEn": "In Spain, espresso with condensed milk is un café bombón, and a Spanish latte adds milk too.", "countValue": null},
  {"id": "a1_con_hielo", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "con hielo", "article": "", "gender": null, "syllables": ["con", "hie", "lo"], "stress": [1], "phonetic": "kohn YEH-loh", "en": "with ice", "ttsText": "con hielo", "carrierText": null, "artId": "con_hielo", "voice": "adult", "noteEn": "Silent h plus ie makes a smooth y sound: YEH-loh.", "countValue": null},
  {"id": "a1_caliente", "track": "adult", "unitId": "a1", "kind": "word", "es": "caliente", "article": "", "gender": null, "syllables": ["ca", "lien", "te"], "stress": [1], "phonetic": "kah-LYEHN-teh", "en": "hot", "ttsText": "caliente", "carrierText": null, "artId": "caliente", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a1_sin_azucar", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "sin azúcar", "article": "", "gender": null, "syllables": ["sin", "a", "zú", "car"], "stress": [2], "phonetic": "seen ah-THOO-kahr", "en": "without sugar", "ttsText": "sin azúcar", "carrierText": null, "artId": "sin_azucar", "voice": "adult", "noteEn": "In Spain, z sounds like soft th: ah-THOO-kahr. In Latin America it sounds like s.", "countValue": null},
  {"id": "a1_un_poco_de_canela", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "un poco de canela", "article": "un", "gender": "m", "syllables": ["po", "co", "de", "ca", "ne", "la"], "stress": [0, 4], "phonetic": "oon POH-koh deh kah-NEH-lah", "en": "a little cinnamon", "ttsText": "un poco de canela", "carrierText": null, "artId": "canela", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a1_para_llevar", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "para llevar", "article": "", "gender": null, "syllables": ["pa", "ra", "lle", "var"], "stress": [3], "phonetic": "pah-rah yeh-BAHR", "en": "to take away", "ttsText": "para llevar", "carrierText": null, "artId": "para_llevar", "voice": "adult", "noteEn": "Handy for takeaway drinks and food across Spain.", "countValue": null},
  {"id": "a1_para_tomar_aqui", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "para tomar aquí", "article": "", "gender": null, "syllables": ["pa", "ra", "to", "mar", "a", "quí"], "stress": [3, 5], "phonetic": "pah-rah toh-MAHR ah-KEE", "en": "to have here", "ttsText": "para tomar aquí", "carrierText": null, "artId": "para_tomar_aqui", "voice": "adult", "noteEn": "Natural phrase in Spanish cafés when sitting inside or on a terraza.", "countValue": null},
  {"id": "a1_cuanto_cuesta", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "¿Cuánto cuesta?", "article": "", "gender": null, "syllables": ["cuán", "to", "cues", "ta"], "stress": [0, 2], "phonetic": "KWAHN-toh KWEHS-tah", "en": "how much does it cost?", "ttsText": "¿Cuánto cuesta?", "carrierText": null, "artId": "cuanto_cuesta", "voice": "adult", "noteEn": "Question words always wear a beat mark. In Spanish cafés you also hear ¿Cuánto es?", "countValue": null},
  {"id": "a1_la_cuenta", "track": "adult", "unitId": "a1", "kind": "phrase", "es": "La cuenta, por favor", "article": "la", "gender": "f", "syllables": ["cuen", "ta", "por", "fa", "vor"], "stress": [0, 4], "phonetic": "lah KWEHN-tah pohr fah-BOHR", "en": "the bill, please", "ttsText": "La cuenta, por favor", "carrierText": null, "artId": "la_cuenta", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a2_hola_como_estas", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "¡Hola! ¿Cómo estás?", "article": "", "gender": null, "syllables": ["ho", "la", "có", "mo", "es", "tás"], "stress": [0, 2, 5], "phonetic": "OH-lah KOH-moh ehs-TAHS", "en": "hi! how are you?", "ttsText": "¡Hola! ¿Cómo estás?", "carrierText": null, "artId": "hola_como_estas", "voice": "adult", "noteEn": "Informal tú form (plural in Spain: ¿Cómo estáis?). You will also hear ¿Qué tal? everywhere in Spain.", "countValue": null},
  {"id": "a2_muy_bien_gracias", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "Muy bien, gracias", "article": "", "gender": null, "syllables": ["muy", "bien", "gra", "cias"], "stress": [1, 2], "phonetic": "mwee BYEHN GRAH-thyahs", "en": "very well, thank you", "ttsText": "Muy bien, gracias", "carrierText": null, "artId": "muy_bien_gracias", "voice": "adult", "noteEn": "In Spain, gracias uses soft th on -cias. Unstressed muy glides smoothly as mwee before bien.", "countValue": null},
  {"id": "a2_mucho_gusto", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "Mucho gusto", "article": "", "gender": null, "syllables": ["mu", "cho", "gus", "to"], "stress": [0, 2], "phonetic": "MOO-choh GOOS-toh", "en": "nice to meet you", "ttsText": "Mucho gusto", "carrierText": null, "artId": "mucho_gusto", "voice": "adult", "noteEn": "In Spain people also love saying encantado (man) or encantada (woman).", "countValue": null},
  {"id": "a2_me_llamo", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "Me llamo...", "article": "", "gender": null, "syllables": ["me", "lla", "mo"], "stress": [1], "phonetic": "meh YAH-moh", "en": "my name is...", "ttsText": "Me llamo", "carrierText": null, "artId": "me_llamo", "voice": "adult", "noteEn": "Literally \"I call myself\". Follow with your own name.", "countValue": null},
  {"id": "a2_de_donde_eres", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "¿De dónde eres?", "article": "", "gender": null, "syllables": ["de", "dón", "de", "e", "res"], "stress": [1, 3], "phonetic": "deh DOHN-deh EH-rehs", "en": "where are you from?", "ttsText": "¿De dónde eres?", "carrierText": null, "artId": "de_donde_eres", "voice": "adult", "noteEn": "Informal tú form. Polite version: ¿De dónde es usted?", "countValue": null},
  {"id": "a2_hasta_manana", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "Hasta mañana", "article": "", "gender": null, "syllables": ["has", "ta", "ma", "ña", "na"], "stress": [3], "phonetic": "ahs-tah mah-NYAH-nah", "en": "see you tomorrow", "ttsText": "Hasta mañana", "carrierText": null, "artId": "hasta_manana", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a2_hasta_luego", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "Hasta luego", "article": "", "gender": null, "syllables": ["has", "ta", "lue", "go"], "stress": [2], "phonetic": "ahs-tah LWEH-goh", "en": "see you later", "ttsText": "Hasta luego", "carrierText": null, "artId": "hasta_luego", "voice": "adult", "noteEn": "In Spain, informal plural \"you\" is vosotros (Latin America uses ustedes).", "countValue": null},
  {"id": "a2_disculpa", "track": "adult", "unitId": "a2", "kind": "word", "es": "Disculpa", "article": "", "gender": null, "syllables": ["dis", "cul", "pa"], "stress": [1], "phonetic": "dees-KOOL-pah", "en": "excuse me", "ttsText": "Disculpa", "carrierText": null, "artId": "disculpa", "voice": "adult", "noteEn": "Very handy! In Spain you will also hear perdona a lot; polite version is disculpe.", "countValue": null},
  {"id": "a2_perdon", "track": "adult", "unitId": "a2", "kind": "word", "es": "Perdón", "article": "", "gender": null, "syllables": ["per", "dón"], "stress": [1], "phonetic": "pehr-DOHN", "en": "sorry", "ttsText": "Perdón", "carrierText": null, "artId": "perdon", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a2_que_buen_dia", "track": "adult", "unitId": "a2", "kind": "phrase", "es": "¡Qué buen día!", "article": "", "gender": null, "syllables": ["qué", "buen", "dí", "a"], "stress": [0, 2], "phonetic": "KEH bwehn DEE-ah", "en": "what a lovely day!", "ttsText": "¡Qué buen día!", "carrierText": null, "artId": "que_buen_dia", "voice": "adult", "noteEn": "Bueno shortens to buen before a masculine singular noun like día.", "countValue": null},
  {"id": "a3_no_entiendo", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "No entiendo", "article": "", "gender": null, "syllables": ["no", "en", "tien", "do"], "stress": [0, 2], "phonetic": "NOH ehn-TYEHN-doh", "en": "I do not understand", "ttsText": "No entiendo", "carrierText": null, "artId": "no_entiendo", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a3_mas_despacio", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "Más despacio, por favor", "article": "", "gender": null, "syllables": ["más", "des", "pa", "cio", "por", "fa", "vor"], "stress": [0, 2, 6], "phonetic": "MAHS dehs-PAH-thyoh pohr fah-BOHR", "en": "slower, please", "ttsText": "Más despacio, por favor", "carrierText": null, "artId": "mas_despacio", "voice": "adult", "noteEn": "Notice -cio uses soft th in Spain. Más carries a beat mark when it means more.", "countValue": null},
  {"id": "a3_puede_repetir", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "¿Puede repetir?", "article": "", "gender": null, "syllables": ["pue", "de", "re", "pe", "tir"], "stress": [0, 4], "phonetic": "PWEH-deh rreh-peh-TEER", "en": "can you repeat?", "ttsText": "¿Puede repetir?", "carrierText": null, "artId": "puede_repetir", "voice": "adult", "noteEn": "Polite usted form, ideal in cafés, shops, and hotels.", "countValue": null},
  {"id": "a3_como_se_dice", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "¿Cómo se dice...?", "article": "", "gender": null, "syllables": ["có", "mo", "se", "di", "ce"], "stress": [0, 3], "phonetic": "KOH-moh seh DEE-theh", "en": "how do you say...?", "ttsText": "¿Cómo se dice?", "carrierText": null, "artId": "como_se_dice", "voice": "adult", "noteEn": "In Spain, c before e sounds like soft th: DEE-theh.", "countValue": null},
  {"id": "a3_donde_esta_el_bano", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "¿Dónde está el baño?", "article": "", "gender": null, "syllables": ["dón", "de", "es", "tá", "el", "ba", "ño"], "stress": [0, 3, 5], "phonetic": "DOHN-deh ehs-TAH ehl BAH-nyoh", "en": "where is the toilet?", "ttsText": "¿Dónde está el baño?", "carrierText": null, "artId": "donde_esta_el_bano", "voice": "adult", "noteEn": "El baño is understood everywhere; in Spain signs also say los servicios or el aseo.", "countValue": null},
  {"id": "a3_necesito_ayuda", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "Necesito ayuda", "article": "", "gender": null, "syllables": ["ne", "ce", "si", "to", "a", "yu", "da"], "stress": [2, 5], "phonetic": "neh-theh-SEE-toh ah-YOO-dah", "en": "I need help", "ttsText": "Necesito ayuda", "carrierText": null, "artId": "necesito_ayuda", "voice": "adult", "noteEn": "Soft th on -ce- in Spain: neh-theh-SEE-toh.", "countValue": null},
  {"id": "a3_un_momento", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "Un momento, por favor", "article": "un", "gender": "m", "syllables": ["mo", "men", "to", "por", "fa", "vor"], "stress": [1, 5], "phonetic": "oon moh-MEHN-toh pohr fah-BOHR", "en": "one moment, please", "ttsText": "Un momento, por favor", "carrierText": null, "artId": "un_momento", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a3_esta_bien", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "Vale, está bien", "article": "", "gender": null, "syllables": ["va", "le", "es", "tá", "bien"], "stress": [0, 3, 4], "phonetic": "BAH-leh ehs-TAH BYEHN", "en": "okay, that is fine", "ttsText": "Vale, está bien", "carrierText": null, "artId": "esta_bien", "voice": "adult", "noteEn": "Vale (BAH-leh; Spanish v and b share the same sound) is the everyday \"okay\" word in Spain! In Latin America people usually say está bien.", "countValue": null},
  {"id": "a3_lo_siento", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "Lo siento", "article": "", "gender": null, "syllables": ["lo", "sien", "to"], "stress": [1], "phonetic": "loh SYEHN-toh", "en": "I am sorry", "ttsText": "Lo siento", "carrierText": null, "artId": "lo_siento", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a3_claro_que_si", "track": "adult", "unitId": "a3", "kind": "phrase", "es": "¡Claro que sí!", "article": "", "gender": null, "syllables": ["cla", "ro", "que", "sí"], "stress": [0, 3], "phonetic": "KLAH-roh keh SEE", "en": "of course!", "ttsText": "¡Claro que sí!", "carrierText": null, "artId": "claro_que_si", "voice": "adult", "noteEn": "Sí wears a beat mark when it means yes.", "countValue": null},
  {"id": "a4_veinte", "track": "adult", "unitId": "a4", "kind": "word", "es": "veinte", "article": "", "gender": null, "syllables": ["vein", "te"], "stress": [0], "phonetic": "BEYN-teh", "en": "twenty", "ttsText": "veinte", "carrierText": null, "artId": "veinte", "voice": "adult", "noteEn": "From 21 to 29, numbers stay as one word: veintiuno, veintidós.", "countValue": null},
  {"id": "a4_cincuenta", "track": "adult", "unitId": "a4", "kind": "word", "es": "cincuenta", "article": "", "gender": null, "syllables": ["cin", "cuen", "ta"], "stress": [1], "phonetic": "theen-KWEHN-tah", "en": "fifty", "ttsText": "cincuenta", "carrierText": null, "artId": "cincuenta", "voice": "adult", "noteEn": "Soft th on ci- in Spain: theen-KWEHN-tah.", "countValue": null},
  {"id": "a4_cien", "track": "adult", "unitId": "a4", "kind": "word", "es": "cien", "article": "", "gender": null, "syllables": ["cien"], "stress": [0], "phonetic": "thyehn", "en": "one hundred", "ttsText": "cien", "carrierText": null, "artId": "cien", "voice": "adult", "noteEn": "Exact 100 is cien (soft th in Spain); from 101 to 199 use ciento.", "countValue": null},
  {"id": "a4_a_que_hora_abre", "track": "adult", "unitId": "a4", "kind": "phrase", "es": "¿A qué hora abre?", "article": "", "gender": null, "syllables": ["a", "qué", "ho", "ra", "a", "bre"], "stress": [1, 2, 4], "phonetic": "ah KEH OH-rah AH-breh", "en": "what time does it open?", "ttsText": "¿A qué hora abre?", "carrierText": null, "artId": "a_que_hora_abre", "voice": "adult", "noteEn": "Remember the h in hora is silent: OH-rah.", "countValue": null},
  {"id": "a4_hoy", "track": "adult", "unitId": "a4", "kind": "word", "es": "hoy", "article": "", "gender": null, "syllables": ["hoy"], "stress": [0], "phonetic": "oy", "en": "today", "ttsText": "hoy", "carrierText": null, "artId": "hoy", "voice": "adult", "noteEn": "One crisp beat with silent h: oy.", "countValue": null},
  {"id": "a4_manana", "track": "adult", "unitId": "a4", "kind": "word", "es": "mañana", "article": "", "gender": null, "syllables": ["ma", "ña", "na"], "stress": [1], "phonetic": "mah-NYAH-nah", "en": "tomorrow", "ttsText": "mañana", "carrierText": null, "artId": "manana", "voice": "adult", "noteEn": "Context tells you whether mañana means tomorrow or morning (la mañana).", "countValue": null},
  {"id": "a4_aceptan_tarjeta", "track": "adult", "unitId": "a4", "kind": "phrase", "es": "¿Aceptan tarjeta?", "article": "", "gender": null, "syllables": ["a", "cep", "tan", "tar", "je", "ta"], "stress": [1, 4], "phonetic": "ah-THEHP-tahn tahr-KHEH-tah", "en": "do you accept card?", "ttsText": "¿Aceptan tarjeta?", "carrierText": null, "artId": "aceptan_tarjeta", "voice": "adult", "noteEn": "Features both Spain sounds: soft th in -cep- and firmer kh in -je-.", "countValue": null},
  {"id": "a4_en_efectivo", "track": "adult", "unitId": "a4", "kind": "phrase", "es": "en efectivo", "article": "", "gender": null, "syllables": ["en", "e", "fec", "ti", "vo"], "stress": [3], "phonetic": "ehn eh-fehk-TEE-boh", "en": "in cash", "ttsText": "en efectivo", "carrierText": null, "artId": "en_efectivo", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a4_tiene_mas_grande", "track": "adult", "unitId": "a4", "kind": "phrase", "es": "¿Tiene más grande?", "article": "", "gender": null, "syllables": ["tie", "ne", "más", "gran", "de"], "stress": [0, 2, 3], "phonetic": "TYEH-neh MAHS GRAHN-deh", "en": "do you have a bigger one?", "ttsText": "¿Tiene más grande?", "carrierText": null, "artId": "tiene_mas_grande", "voice": "adult", "noteEn": "Short for ¿Tiene uno más grande? For clothes, add una talla (a size).", "countValue": null},
  {"id": "a4_quisiera_comprar_esto", "track": "adult", "unitId": "a4", "kind": "phrase", "es": "Quisiera comprar esto", "article": "", "gender": null, "syllables": ["qui", "sie", "ra", "com", "prar", "es", "to"], "stress": [1, 4, 5], "phonetic": "kee-SYEH-rah kohm-PRAHR EHS-toh", "en": "I would like to buy this", "ttsText": "Quisiera comprar esto", "carrierText": null, "artId": "quisiera_comprar_esto", "voice": "adult", "noteEn": "Quisiera sounds extra polite. In Spain shops you also hear me llevo esto (I will take this).", "countValue": null},
  {"id": "a5_la_estacion", "track": "adult", "unitId": "a5", "kind": "word", "es": "la estación", "article": "la", "gender": "f", "syllables": ["es", "ta", "ción"], "stress": [2], "phonetic": "lah ehs-tah-THYOHN", "en": "the station", "ttsText": "la estación", "carrierText": null, "artId": "estacion", "voice": "adult", "noteEn": "Shortcut: -tion words become -ción (almost always feminine). Soft th on -ción in Spain.", "countValue": null},
  {"id": "a5_el_aeropuerto", "track": "adult", "unitId": "a5", "kind": "word", "es": "el aeropuerto", "article": "el", "gender": "m", "syllables": ["a", "e", "ro", "puer", "to"], "stress": [3], "phonetic": "ehl ah-eh-roh-PWEHR-toh", "en": "the airport", "ttsText": "el aeropuerto", "carrierText": null, "artId": "aeropuerto", "voice": "adult", "noteEn": "Two strong vowels split at the start: a-e-ro-puer-to.", "countValue": null},
  {"id": "a5_el_autobus", "track": "adult", "unitId": "a5", "kind": "word", "es": "el autobús", "article": "el", "gender": "m", "syllables": ["au", "to", "bús"], "stress": [2], "phonetic": "ehl ow-toh-BOOS", "en": "the bus", "ttsText": "el autobús", "carrierText": null, "artId": "autobus", "voice": "adult", "noteEn": "Standard in Spain (informally el bus). In Mexico people often say el camión.", "countValue": null},
  {"id": "a5_el_mapa", "track": "adult", "unitId": "a5", "kind": "word", "es": "el mapa", "article": "el", "gender": "m", "syllables": ["ma", "pa"], "stress": [0], "phonetic": "ehl MAH-pah", "en": "the map", "ttsText": "el mapa", "carrierText": null, "artId": "mapa", "voice": "adult", "noteEn": "Memorable exception: ends in -a, yet it is masculine (el mapa).", "countValue": null},
  {"id": "a5_a_la_derecha", "track": "adult", "unitId": "a5", "kind": "phrase", "es": "a la derecha", "article": "", "gender": null, "syllables": ["a", "la", "de", "re", "cha"], "stress": [3], "phonetic": "ah lah deh-REH-chah", "en": "to the right", "ttsText": "a la derecha", "carrierText": null, "artId": "a_la_derecha", "voice": "adult", "noteEn": null, "countValue": null},
  {"id": "a5_a_la_izquierda", "track": "adult", "unitId": "a5", "kind": "phrase", "es": "a la izquierda", "article": "", "gender": null, "syllables": ["a", "la", "iz", "quier", "da"], "stress": [3], "phonetic": "ah lah eeth-KYEHR-dah", "en": "to the left", "ttsText": "a la izquierda", "carrierText": null, "artId": "a_la_izquierda", "voice": "adult", "noteEn": "Soft th on z in Spain (eeth-), and qu is always a hard k with silent u.", "countValue": null},
  {"id": "a5_todo_recto", "track": "adult", "unitId": "a5", "kind": "phrase", "es": "todo recto", "article": "", "gender": null, "syllables": ["to", "do", "rec", "to"], "stress": [0, 2], "phonetic": "TOH-doh RREHK-toh", "en": "straight ahead", "ttsText": "todo recto", "carrierText": null, "artId": "todo_recto", "voice": "adult", "noteEn": "Everyday Spain phrasing (initial r rolls strongly)! In much of Latin America people say todo derecho.", "countValue": null},
  {"id": "a5_esta_cerca", "track": "adult", "unitId": "a5", "kind": "phrase", "es": "¿Está cerca?", "article": "", "gender": null, "syllables": ["es", "tá", "cer", "ca"], "stress": [1, 2], "phonetic": "ehs-TAH THEHR-kah", "en": "is it close by?", "ttsText": "¿Está cerca?", "carrierText": null, "artId": "esta_cerca", "voice": "adult", "noteEn": "Notice cerca has soft th (THEHR-) followed by hard k (-kah) in Spain.", "countValue": null},
  {"id": "a5_tengo_una_reserva", "track": "adult", "unitId": "a5", "kind": "phrase", "es": "Tengo una reserva", "article": "", "gender": null, "syllables": ["ten", "go", "u", "na", "re", "ser", "va"], "stress": [0, 5], "phonetic": "TEHN-goh oo-nah rreh-SEHR-bah", "en": "I have a booking", "ttsText": "Tengo una reserva", "carrierText": null, "artId": "reserva", "voice": "adult", "noteEn": "Natural in Spain (initial r rolls strongly, v sounds like b)! In much of Latin America people say una reservación.", "countValue": null},
  {"id": "a5_el_medico", "track": "adult", "unitId": "a5", "kind": "word", "es": "el médico", "article": "el", "gender": "m", "syllables": ["mé", "di", "co"], "stress": [0], "phonetic": "ehl MEH-dee-koh", "en": "the doctor", "ttsText": "el médico", "carrierText": null, "artId": "medico", "voice": "adult", "noteEn": "Everyday word in Spain; you can also say el doctor or la doctora.", "countValue": null},
  {"id": "a6_quiero", "track": "adult", "unitId": "a6", "kind": "word", "es": "quiero", "article": "", "gender": null, "syllables": ["quie", "ro"], "stress": [0], "phonetic": "KYEH-roh", "en": "I want", "ttsText": "quiero", "carrierText": null, "artId": "verb_quiero", "voice": "adult", "noteEn": "Power starter #1: add a noun (quiero café) or an action (quiero ir).", "countValue": null},
  {"id": "a6_tengo", "track": "adult", "unitId": "a6", "kind": "word", "es": "tengo", "article": "", "gender": null, "syllables": ["ten", "go"], "stress": [0], "phonetic": "TEHN-goh", "en": "I have", "ttsText": "tengo", "carrierText": null, "artId": "verb_tengo", "voice": "adult", "noteEn": "Power starter #2: used for things and feelings (tengo sueño).", "countValue": null},
  {"id": "a6_voy_a", "track": "adult", "unitId": "a6", "kind": "phrase", "es": "voy a", "article": "", "gender": null, "syllables": ["voy", "a"], "stress": [0], "phonetic": "BOY ah", "en": "I am going to", "ttsText": "voy a", "carrierText": null, "artId": "verb_voy_a", "voice": "adult", "noteEn": "Power starter #3: instant future! Add any action ending in -ar, -er, or -ir. Spanish v sounds like soft b (BOY ah).", "countValue": null},
  {"id": "a6_puedo", "track": "adult", "unitId": "a6", "kind": "word", "es": "puedo", "article": "", "gender": null, "syllables": ["pue", "do"], "stress": [0], "phonetic": "PWEH-doh", "en": "I can", "ttsText": "puedo", "carrierText": null, "artId": "verb_puedo", "voice": "adult", "noteEn": "Power starter #4: super flexible for questions (¿Puedo pasar?).", "countValue": null},
  {"id": "a6_la_nacion", "track": "adult", "unitId": "a6", "kind": "word", "es": "la nación", "article": "la", "gender": "f", "syllables": ["na", "ción"], "stress": [1], "phonetic": "lah nah-THYOHN", "en": "the nation", "ttsText": "la nación", "carrierText": null, "artId": "nacion", "voice": "adult", "noteEn": "Cognate shortcut: English -tion becomes Spanish -ción (almost always feminine).", "countValue": null},
  {"id": "a6_la_ciudad", "track": "adult", "unitId": "a6", "kind": "word", "es": "la ciudad", "article": "la", "gender": "f", "syllables": ["ciu", "dad"], "stress": [1], "phonetic": "lah thyoo-DAHD", "en": "the city", "ttsText": "la ciudad", "carrierText": null, "artId": "ciudad", "voice": "adult", "noteEn": "Cognate shortcut: English -ty often becomes Spanish -dad (soft th on ci- in Spain).", "countValue": null},
  {"id": "a6_la_musica", "track": "adult", "unitId": "a6", "kind": "word", "es": "la música", "article": "la", "gender": "f", "syllables": ["mú", "si", "ca"], "stress": [0], "phonetic": "lah MOO-see-kah", "en": "the music", "ttsText": "la música", "carrierText": null, "artId": "musica", "voice": "adult", "noteEn": "Beat mark on mú- pulls the stress to the very first beat.", "countValue": null},
  {"id": "a6_el_telefono", "track": "adult", "unitId": "a6", "kind": "word", "es": "el teléfono", "article": "el", "gender": "m", "syllables": ["te", "lé", "fo", "no"], "stress": [1], "phonetic": "ehl teh-LEH-foh-noh", "en": "the phone", "ttsText": "el teléfono", "carrierText": null, "artId": "telefono", "voice": "adult", "noteEn": "For a mobile phone in Spain, say el móvil (in Latin America: el celular).", "countValue": null},
  {"id": "a6_el_problema", "track": "adult", "unitId": "a6", "kind": "word", "es": "el problema", "article": "el", "gender": "m", "syllables": ["pro", "ble", "ma"], "stress": [1], "phonetic": "ehl proh-BLEH-mah", "en": "the problem", "ttsText": "el problema", "carrierText": null, "artId": "problema", "voice": "adult", "noteEn": "Memorable exception: Greek-origin -ma words are usually masculine (el problema).", "countValue": null},
  {"id": "a6_perfectamente", "track": "adult", "unitId": "a6", "kind": "word", "es": "perfectamente", "article": "", "gender": null, "syllables": ["per", "fec", "ta", "men", "te"], "stress": [3], "phonetic": "pehr-fehk-tah-MEHN-teh", "en": "perfectly", "ttsText": "perfectamente", "carrierText": null, "artId": "perfectamente", "voice": "adult", "noteEn": "Cognate shortcut: English -ly becomes Spanish -mente.", "countValue": null},
  {"id": "ph_a", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "A", "article": "", "gender": null, "syllables": ["a"], "stress": [0], "phonetic": "ah (like father)", "en": "pure vowel A", "ttsText": "a, agua, casa", "carrierText": "a, agua, casa", "artId": "ph_a", "voice": "adult", "noteEn": "Always short and crisp ah: agua, casa.", "countValue": null},
  {"id": "ph_e", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "E", "article": "", "gender": null, "syllables": ["e"], "stress": [0], "phonetic": "eh (like pet)", "en": "pure vowel E", "ttsText": "e, leche, mesa", "carrierText": "e, leche, mesa", "artId": "ph_e", "voice": "adult", "noteEn": "Always eh, never gliding to ay: leche, mesa.", "countValue": null},
  {"id": "ph_i", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "I", "article": "", "gender": null, "syllables": ["i"], "stress": [0], "phonetic": "ee (like see)", "en": "pure vowel I", "ttsText": "i, sí, piña", "carrierText": "i, sí, piña", "artId": "ph_i", "voice": "adult", "noteEn": "Always ee like in see: sí, piña.", "countValue": null},
  {"id": "ph_o", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "O", "article": "", "gender": null, "syllables": ["o"], "stress": [0], "phonetic": "oh (short crisp o)", "en": "pure vowel O", "ttsText": "o, hola, sol", "carrierText": "o, hola, sol", "artId": "ph_o", "voice": "adult", "noteEn": "Short clean oh with no trailing w glide: hola, sol.", "countValue": null},
  {"id": "ph_u", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "U", "article": "", "gender": null, "syllables": ["u"], "stress": [0], "phonetic": "oo (like food)", "en": "pure vowel U", "ttsText": "u, uno, luna", "carrierText": "u, uno, luna", "artId": "ph_u", "voice": "adult", "noteEn": "Always oo like in food: uno, luna.", "countValue": null},
  {"id": "ph_enie", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "Ñ", "article": "", "gender": null, "syllables": ["ñ"], "stress": [0], "phonetic": "ny (like canyon)", "en": "letter Ñ", "ttsText": "eñe, niño, mañana", "carrierText": "eñe, niño, mañana", "artId": "ph_enie", "voice": "adult", "noteEn": "Its own letter! Sounds like ny in canyon: niño, mañana, baño.", "countValue": null},
  {"id": "ph_ll", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "LL", "article": "", "gender": null, "syllables": ["ll"], "stress": [0], "phonetic": "y (like yes)", "en": "digraph LL", "ttsText": "elle, lluvia, me llamo", "carrierText": "elle, lluvia, me llamo", "artId": "ph_ll", "voice": "adult", "noteEn": "In modern Spain, ll and y usually share the gentle y sound (yeísmo).", "countValue": null},
  {"id": "ph_rr", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "RR", "article": "", "gender": null, "syllables": ["rr"], "stress": [0], "phonetic": "strong rolled r", "en": "digraph RR", "ttsText": "erre, perro, correr", "carrierText": "erre, perro, correr", "artId": "ph_rr", "voice": "adult", "noteEn": "Strong trilled r between vowels (perro, correr) and also for a single r at the very start of a word (rojo, rana). Compare perro (dog) with pero (but).", "countValue": null},
  {"id": "ph_j", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "J", "article": "", "gender": null, "syllables": ["j"], "stress": [0], "phonetic": "firmer kh (like loch)", "en": "letter J", "ttsText": "jota, rojo, jardín", "carrierText": "jota, rojo, jardín", "artId": "ph_j", "voice": "adult", "noteEn": "In Spain, j has a firmer breathy kh sound like Scottish loch. Softer h in southern Spain and Latin America.", "countValue": null},
  {"id": "ph_h", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "H", "article": "", "gender": null, "syllables": ["h"], "stress": [0], "phonetic": "always silent", "en": "silent H", "ttsText": "hache, hola, helado", "carrierText": "hache, hola, helado", "artId": "ph_h", "voice": "adult", "noteEn": "Silent everywhere on its own! Hola and ola sound identical.", "countValue": null},
  {"id": "ph_c", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "C", "article": "", "gender": null, "syllables": ["c"], "stress": [0], "phonetic": "k (ca/co/cu) or th (ce/ci)", "en": "letter C", "ttsText": "ce, café, cielo", "carrierText": "ce, café, cielo", "artId": "ph_c", "voice": "adult", "noteEn": "Before a, o, u say k (café). Before e, i in Spain say soft th like think (cielo). In Latin America it sounds like s.", "countValue": null},
  {"id": "ph_g", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "G", "article": "", "gender": null, "syllables": ["g"], "stress": [0], "phonetic": "g (ga/go/gu), kh (ge/gi), gw (gü)", "en": "letter G and GÜ", "ttsText": "ge, gato, gente, pingüino", "carrierText": "ge, gato, gente, pingüino", "artId": "ph_g", "voice": "adult", "noteEn": "Hard g in gato, firmer kh in gente (Spain), and ü wakes up the u in pingüino.", "countValue": null},
  {"id": "ph_qu", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "QU", "article": "", "gender": null, "syllables": ["qu"], "stress": [0], "phonetic": "always k (silent u)", "en": "digraph QU", "ttsText": "cu, queso, aquí", "carrierText": "cu, queso, aquí", "artId": "ph_qu", "voice": "adult", "noteEn": "Before e or i, qu always sounds like k and the u stays silent: queso, aquí.", "countValue": null},
  {"id": "ph_z", "track": "shared", "unitId": "sound", "kind": "phonics", "es": "Z", "article": "", "gender": null, "syllables": ["z"], "stress": [0], "phonetic": "soft th (like think)", "en": "letter Z", "ttsText": "zeta, zumo, azul, azúcar", "carrierText": "zeta, zumo, azul, azúcar", "artId": "ph_z", "voice": "adult", "noteEn": "In Spain, z sounds like soft th in think (zumo, azul, azúcar). In Latin America and parts of southern Spain it sounds like s.", "countValue": null},
]);

export const CARD_BY_ID = deepFreeze(toNullProtoMap(CARDS));

export const PHONICS_IDS = deepFreeze(["ph_a", "ph_e", "ph_i", "ph_o", "ph_u", "ph_enie", "ph_ll", "ph_rr", "ph_j", "ph_h", "ph_c", "ph_g", "ph_qu", "ph_z"]);

export const MINIMAL_PAIRS = deepFreeze([
  {"id": "mp_pero_perro", "a": "pero", "b": "perro", "aEn": "but", "bEn": "dog", "hintEn": "One soft tap of r vs a strong rolled rr.", "focusId": "ph_rr", "audioIdA": "mp_pero", "audioIdB": "mp_perro"},
  {"id": "mp_caro_carro", "a": "caro", "b": "carro", "aEn": "expensive", "bEn": "cart / car", "hintEn": "One soft tap of r vs a strong rolled rr. In Spain car is el coche.", "focusId": "ph_rr", "audioIdA": "mp_caro", "audioIdB": "mp_carro"},
  {"id": "mp_casa_caza", "a": "casa", "b": "caza", "aEn": "house", "bEn": "hunt", "hintEn": "Spain clarity (distinción): s sounds like s, while z sounds like soft th (think).", "focusId": "ph_z", "audioIdA": "mp_casa", "audioIdB": "mp_caza"},
  {"id": "mp_tasa_taza", "a": "tasa", "b": "taza", "aEn": "rate", "bEn": "mug", "hintEn": "In Spain, s and z sound clearly different: TAH-sah vs TAH-thah.", "focusId": "ph_z", "audioIdA": "mp_tasa", "audioIdB": "mp_taza"},
  {"id": "mp_siento_ciento", "a": "siento", "b": "ciento", "aEn": "I feel", "bEn": "hundred", "hintEn": "In Spain, s stays s (SYEHN-toh) while ci sounds like soft th (THYEHN-toh).", "focusId": "ph_c", "audioIdA": "mp_siento", "audioIdB": "mp_ciento"},
  {"id": "mp_si_si_acc", "a": "si", "b": "sí", "aEn": "if", "bEn": "yes", "hintEn": "They sound alike, and the beat mark tells you it means yes.", "focusId": "ph_i", "audioIdA": "mp_si_if", "audioIdB": "mp_si_yes"},
  {"id": "mp_hola_ola", "a": "hola", "b": "ola", "aEn": "hello", "bEn": "wave", "hintEn": "Because h is always silent, hola and ola sound identical.", "focusId": "ph_h", "audioIdA": "mp_hola", "audioIdB": "mp_ola"},
  {"id": "mp_esta_esta_acc", "a": "esta", "b": "está", "aEn": "this", "bEn": "is", "hintEn": "Beat on es- means this; beat on -tá means is.", "focusId": "ph_a", "audioIdA": "mp_esta_this", "audioIdB": "mp_esta_is"},
  {"id": "mp_el_el_acc", "a": "el", "b": "él", "aEn": "the", "bEn": "he", "hintEn": "The beat mark turns the into he.", "focusId": "ph_e", "audioIdA": "mp_el_the", "audioIdB": "mp_el_he"},
]);

export const PHRASES = deepFreeze([
  {"id": "phr_c1_hola_feliz", "track": "child", "unitId": "c1", "en": "Hello! Good morning. I am happy.", "es": "¡Hola! Buenos días, estoy feliz.", "audioId": "phr_c1_hola_feliz", "artId": "estoy_feliz", "blocks": [{"id": "b1", "text": "¡Hola!", "role": "opener"}, {"id": "b2", "text": "Buenos días,", "role": "detail"}, {"id": "b3", "text": "estoy feliz.", "role": "action"}], "distractors": [{"id": "d1", "text": "tengo sueño.", "role": "action"}]},
  {"id": "phr_c1_gracias", "track": "child", "unitId": "c1", "en": "Yes, please. Thank you!", "es": "Sí, por favor. ¡Gracias!", "audioId": "phr_c1_gracias", "artId": "por_favor", "blocks": [{"id": "b1", "text": "Sí,", "role": "opener"}, {"id": "b2", "text": "por favor.", "role": "polite"}, {"id": "b3", "text": "¡Gracias!", "role": "polite"}], "distractors": [{"id": "d1", "text": "No,", "role": "opener"}]},
  {"id": "phr_c2_gato_marron", "track": "child", "unitId": "c2", "en": "The cat is brown and white.", "es": "El gato es marrón y blanco.", "audioId": "phr_c2_gato_marron", "artId": "gato", "blocks": [{"id": "b1", "text": "El gato", "role": "item"}, {"id": "b2", "text": "es", "role": "action"}, {"id": "b3", "text": "marrón y blanco.", "role": "detail"}], "distractors": [{"id": "d1", "text": "rojo y azul.", "role": "detail"}]},
  {"id": "phr_c3_rana_verde", "track": "child", "unitId": "c3", "en": "The frog is green.", "es": "La rana es verde.", "audioId": "phr_c3_rana_verde", "artId": "rana", "blocks": [{"id": "b1", "text": "La rana", "role": "item"}, {"id": "b2", "text": "es", "role": "action"}, {"id": "b3", "text": "verde.", "role": "detail"}], "distractors": [{"id": "d1", "text": "El león", "role": "item"}, {"id": "d2", "text": "rosa.", "role": "detail"}]},
  {"id": "phr_c3_pinguino_azul", "track": "child", "unitId": "c3", "en": "I see the dolphin and the penguin.", "es": "Veo al delfín y al pingüino.", "audioId": "phr_c3_pinguino_azul", "artId": "pinguino", "blocks": [{"id": "b1", "text": "Veo", "role": "action"}, {"id": "b2", "text": "al delfín", "role": "item"}, {"id": "b3", "text": "y al pingüino.", "role": "item"}], "distractors": [{"id": "d1", "text": "y al oso.", "role": "item"}]},
  {"id": "phr_c4_me_gusta_helado", "track": "child", "unitId": "c4", "en": "I like ice cream.", "es": "Me gusta el helado.", "audioId": "phr_c4_me_gusta_helado", "artId": "me_gusta_el_helado", "blocks": [{"id": "b1", "text": "Me", "role": "opener"}, {"id": "b2", "text": "gusta", "role": "action"}, {"id": "b3", "text": "el helado.", "role": "item"}], "distractors": [{"id": "d1", "text": "el queso.", "role": "item"}]},
  {"id": "phr_c4_manzana_zumo", "track": "child", "unitId": "c4", "en": "The apple and the juice, please.", "es": "La manzana y el zumo, por favor.", "audioId": "phr_c4_manzana_zumo", "artId": "manzana", "blocks": [{"id": "b1", "text": "La manzana", "role": "item"}, {"id": "b2", "text": "y el zumo,", "role": "item"}, {"id": "b3", "text": "por favor.", "role": "polite"}], "distractors": [{"id": "d1", "text": "y el pan,", "role": "item"}]},
  {"id": "phr_c5_cinco_flores", "track": "child", "unitId": "c5", "en": "Grandma has five flowers.", "es": "La abuela tiene cinco flores.", "audioId": "phr_c5_cinco_flores", "artId": "abuela", "blocks": [{"id": "b1", "text": "La abuela", "role": "item"}, {"id": "b2", "text": "tiene", "role": "action"}, {"id": "b3", "text": "cinco flores.", "role": "detail"}], "distractors": [{"id": "d1", "text": "El abuelo", "role": "item"}]},
  {"id": "phr_c6_sol_vamos", "track": "child", "unitId": "c6", "en": "Look at the sun! Let's go!", "es": "¡Mira el sol! ¡Vamos!", "audioId": "phr_c6_sol_vamos", "artId": "sol", "blocks": [{"id": "b1", "text": "¡Mira", "role": "action"}, {"id": "b2", "text": "el sol!", "role": "item"}, {"id": "b3", "text": "¡Vamos!", "role": "action"}], "distractors": [{"id": "d1", "text": "la luna!", "role": "item"}]},
  {"id": "phr_a1_latte", "track": "adult", "unitId": "a1", "en": "I want a Spanish latte with ice, please.", "es": "Quiero un latte español con hielo, por favor.", "audioId": "phr_a1_latte", "artId": "cafe_con_leche", "blocks": [{"id": "b1", "text": "Quiero", "role": "action"}, {"id": "b2", "text": "un latte español", "role": "item"}, {"id": "b3", "text": "con hielo,", "role": "detail"}, {"id": "b4", "text": "por favor.", "role": "polite"}], "distractors": [{"id": "d1", "text": "sin agua,", "role": "detail"}]},
  {"id": "phr_a1_llevar", "track": "adult", "unitId": "a1", "en": "Could I have a coffee with milk to take away?", "es": "¿Me pones un café con leche para llevar?", "audioId": "phr_a1_llevar", "artId": "para_llevar", "blocks": [{"id": "b1", "text": "¿Me pones", "role": "action"}, {"id": "b2", "text": "un café con leche", "role": "item"}, {"id": "b3", "text": "para llevar?", "role": "place"}], "distractors": [{"id": "d1", "text": "para tomar aquí?", "role": "place"}]},
  {"id": "phr_a2_hola_bien", "track": "adult", "unitId": "a2", "en": "Hi! How are you? Very well, thank you.", "es": "¡Hola! ¿Cómo estás? Muy bien, gracias.", "audioId": "phr_a2_hola_bien", "artId": "hola_como_estas", "blocks": [{"id": "b1", "text": "¡Hola!", "role": "opener"}, {"id": "b2", "text": "¿Cómo estás?", "role": "action"}, {"id": "b3", "text": "Muy bien, gracias.", "role": "polite"}], "distractors": [{"id": "d1", "text": "Hasta mañana.", "role": "polite"}]},
  {"id": "phr_a2_mucho_gusto", "track": "adult", "unitId": "a2", "en": "Nice to meet you. What a lovely day!", "es": "Mucho gusto. ¡Qué buen día!", "audioId": "phr_a2_mucho_gusto", "artId": "mucho_gusto", "blocks": [{"id": "b1", "text": "Mucho gusto.", "role": "opener"}, {"id": "b2", "text": "¡Qué buen", "role": "detail"}, {"id": "b3", "text": "día!", "role": "item"}], "distractors": [{"id": "d1", "text": "noche!", "role": "item"}]},
  {"id": "phr_a3_despacio", "track": "adult", "unitId": "a3", "en": "Okay, no problem. Slower, please.", "es": "Vale, está bien. Más despacio, por favor.", "audioId": "phr_a3_despacio", "artId": "mas_despacio", "blocks": [{"id": "b1", "text": "Vale, está bien.", "role": "opener"}, {"id": "b2", "text": "Más despacio,", "role": "detail"}, {"id": "b3", "text": "por favor.", "role": "polite"}], "distractors": [{"id": "d1", "text": "¡Claro que sí!", "role": "opener"}]},
  {"id": "phr_a3_bano", "track": "adult", "unitId": "a3", "en": "Excuse me, where is the toilet?", "es": "Disculpa, ¿dónde está el baño?", "audioId": "phr_a3_bano", "artId": "donde_esta_el_bano", "blocks": [{"id": "b1", "text": "Disculpa,", "role": "opener"}, {"id": "b2", "text": "¿dónde está", "role": "action"}, {"id": "b3", "text": "el baño?", "role": "place"}], "distractors": [{"id": "d1", "text": "el mapa?", "role": "place"}]},
  {"id": "phr_a4_tarjeta", "track": "adult", "unitId": "a4", "en": "I would like to buy this. Do you accept card?", "es": "Quisiera comprar esto. ¿Aceptan tarjeta?", "audioId": "phr_a4_tarjeta", "artId": "aceptan_tarjeta", "blocks": [{"id": "b1", "text": "Quisiera comprar", "role": "action"}, {"id": "b2", "text": "esto.", "role": "item"}, {"id": "b3", "text": "¿Aceptan tarjeta?", "role": "polite"}], "distractors": [{"id": "d1", "text": "en efectivo.", "role": "detail"}]},
  {"id": "phr_a5_estacion", "track": "adult", "unitId": "a5", "en": "The station is straight ahead, to the right.", "es": "La estación está todo recto, a la derecha.", "audioId": "phr_a5_estacion", "artId": "estacion", "blocks": [{"id": "b1", "text": "La estación", "role": "place"}, {"id": "b2", "text": "está todo recto,", "role": "detail"}, {"id": "b3", "text": "a la derecha.", "role": "place"}], "distractors": [{"id": "d1", "text": "a la izquierda.", "role": "place"}]},
  {"id": "phr_a6_power_verbs", "track": "adult", "unitId": "a6", "en": "I am going to have a coffee with milk today.", "es": "Voy a tomar un café con leche hoy.", "audioId": "phr_a6_power_verbs", "artId": "verb_voy_a", "blocks": [{"id": "b1", "text": "Voy a", "role": "action"}, {"id": "b2", "text": "tomar", "role": "action"}, {"id": "b3", "text": "un café con leche", "role": "item"}, {"id": "b4", "text": "hoy.", "role": "detail"}], "distractors": [{"id": "d1", "text": "Tengo", "role": "action"}, {"id": "d2", "text": "mañana.", "role": "detail"}]},
]);

export const DIALOGUES = deepFreeze([
  {
    "id": "dlg_a1", "track": "adult", "unitId": "a1",
    "titleEn": "Order a Spanish Latte", "titleEs": "Pedir un latte español", "sceneArtId": "scene_cafe",
    "turns": [
      {
        "id": "t1", "speaker": "barista", "speakerName": "Barista",
        "promptEs": "¡Hola! ¿Qué te pongo hoy?", "promptEn": "Hi! What can I get you today?", "audioId": "dlg_a1_t1",
        "choices": [
          {"id": "c1", "textEs": "Quiero un latte español, por favor.", "textEn": "I want a Spanish latte, please.", "audioId": "dlg_a1_t1_ok", "correct": true, "replyEs": "¡Vale! ¿Caliente o con hielo?", "replyEn": "Great! Hot or iced?", "replyAudioId": "dlg_a1_t1_reply"},
          {"id": "c2", "textEs": "Disculpa, ¿dónde está el baño?", "textEn": "Excuse me, where is the toilet?", "audioId": "dlg_a1_t1_no1", "correct": false, "hintEn": "That asks for the toilet. Listen for ordering your drink."},
          {"id": "c3", "textEs": "Hasta mañana, muchas gracias.", "textEn": "See you tomorrow, thank you very much.", "audioId": "dlg_a1_t1_no2", "correct": false, "hintEn": "That says goodbye for today."},
        ]
      },
      {
        "id": "t2", "speaker": "barista", "speakerName": "Barista",
        "promptEs": "¿Caliente o con hielo?", "promptEn": "Hot or iced?", "audioId": "dlg_a1_t2",
        "choices": [
          {"id": "c1", "textEs": "Con hielo y sin azúcar, por favor.", "textEn": "Iced and without sugar, please.", "audioId": "dlg_a1_t2_ok", "correct": true, "replyEs": "¡Vale, perfecto! ¿Para tomar aquí o para llevar?", "replyEn": "Great, perfect! To have here or to take away?", "replyAudioId": "dlg_a1_t2_reply"},
          {"id": "c2", "textEs": "Lo siento, pero no entiendo nada.", "textEn": "I am sorry, but I do not understand anything.", "audioId": "dlg_a1_t2_no1", "correct": false, "hintEn": "Try answering with caliente (hot) or con hielo (iced)."},
          {"id": "c3", "textEs": "Perdona, pero tengo una reserva.", "textEn": "Sorry, but I have a booking.", "audioId": "dlg_a1_t2_no2", "correct": false, "hintEn": "That is for a hotel or table booking."},
        ]
      },
      {
        "id": "t3", "speaker": "barista", "speakerName": "Barista",
        "promptEs": "¿Para tomar aquí o para llevar?", "promptEn": "To have here or to take away?", "audioId": "dlg_a1_t3",
        "choices": [
          {"id": "c1", "textEs": "Para llevar, por favor. ¿Cuánto cuesta?", "textEn": "To take away, please. How much is it?", "audioId": "dlg_a1_t3_ok", "correct": true, "replyEs": "Son tres euros con cincuenta. ¿Con tarjeta o en efectivo?", "replyEn": "That is three euros fifty. By card or in cash?", "replyAudioId": "dlg_a1_t3_reply"},
          {"id": "c2", "textEs": "Muy bien, gracias. ¿Y cómo estás tú?", "textEn": "Very well, thank you. And how are you?", "audioId": "dlg_a1_t3_no1", "correct": false, "hintEn": "That answers how are you. Choose here or take away."},
          {"id": "c3", "textEs": "¡Qué buen día hace hoy en la ciudad!", "textEn": "What a lovely day it is in the city today!", "audioId": "dlg_a1_t3_no2", "correct": false, "hintEn": "Nice small talk, but the barista needs to know whether to pack a cup."},
        ]
      },
      {
        "id": "t4", "speaker": "barista", "speakerName": "Barista",
        "promptEs": "¿Con tarjeta o en efectivo?", "promptEn": "By card or in cash?", "audioId": "dlg_a1_t4",
        "choices": [
          {"id": "c1", "textEs": "Con tarjeta, por favor. Aquí tienes.", "textEn": "By card, please. Here you go.", "audioId": "dlg_a1_t4_ok", "correct": true, "replyEs": "¡Claro que sí! Un momento, por favor.", "replyEn": "Of course! One moment, please.", "replyAudioId": "dlg_a1_t4_reply"},
          {"id": "c2", "textEs": "No, gracias. Prefiero solo agua.", "textEn": "No, thank you. I prefer just water.", "audioId": "dlg_a1_t4_no1", "correct": false, "hintEn": "That asks for water instead of paying. Answer con tarjeta (by card) or en efectivo (in cash)."},
          {"id": "c3", "textEs": "Disculpa, ¿a qué hora abre hoy?", "textEn": "Excuse me, what time does it open today?", "audioId": "dlg_a1_t4_no2", "correct": false, "hintEn": "That asks about opening hours. Say how you want to pay."},
        ]
      },
      {
        "id": "t5", "speaker": "barista", "speakerName": "Barista",
        "promptEs": "Aquí tienes tu latte español con un poco de canela.", "promptEn": "Here is your Spanish latte with a little cinnamon.", "audioId": "dlg_a1_t5",
        "choices": [
          {"id": "c1", "textEs": "¡Muchas gracias! ¡Que tengas buen día!", "textEn": "Thank you very much! Have a lovely day!", "audioId": "dlg_a1_t5_ok", "correct": true, "replyEs": "¡De nada! ¡Que lo disfrutes!", "replyEn": "You are welcome! Enjoy it!", "replyAudioId": "dlg_a1_t5_reply"},
          {"id": "c2", "textEs": "Disculpa, ¿a qué hora abre mañana?", "textEn": "Excuse me, what time does it open tomorrow?", "audioId": "dlg_a1_t5_no1", "correct": false, "hintEn": "That asks about opening hours. Say thank you for your drink."},
          {"id": "c3", "textEs": "Lo siento, pero tengo una reserva.", "textEn": "I am sorry, but I have a booking.", "audioId": "dlg_a1_t5_no2", "correct": false, "hintEn": "That mentions a booking. A warm gracias fits best."},
        ]
      },
    ]
  },
  {
    "id": "dlg_a2", "track": "adult", "unitId": "a2",
    "titleEn": "Meet a Friend", "titleEs": "Conocer a un amigo", "sceneArtId": "scene_meet_friend",
    "turns": [
      {
        "id": "t1", "speaker": "friend", "speakerName": "Lucía",
        "promptEs": "¡Hola! ¿Cómo estás?", "promptEn": "Hi! How are you?", "audioId": "dlg_a2_t1",
        "choices": [
          {"id": "c1", "textEs": "Muy bien, gracias. ¿Y tú?", "textEn": "Very well, thank you. And you?", "audioId": "dlg_a2_t1_ok", "correct": true, "replyEs": "Muy bien también. Me llamo Lucía.", "replyEn": "Very well too. My name is Lucía.", "replyAudioId": "dlg_a2_t1_reply"},
          {"id": "c2", "textEs": "La cuenta, por favor.", "textEn": "The bill, please.", "audioId": "dlg_a2_t1_no1", "correct": false, "hintEn": "That asks for the bill at a café. Answer the greeting first."},
          {"id": "c3", "textEs": "Con hielo y sin azúcar.", "textEn": "With ice and without sugar.", "audioId": "dlg_a2_t1_no2", "correct": false, "hintEn": "That is for a drink. Listen for ¿Cómo estás?"},
        ]
      },
      {
        "id": "t2", "speaker": "friend", "speakerName": "Lucía",
        "promptEs": "Me llamo Lucía. ¿Cómo te llamas?", "promptEn": "My name is Lucía. What is your name?", "audioId": "dlg_a2_t2",
        "choices": [
          {"id": "c1", "textEs": "Me llamo Alex. Mucho gusto.", "textEn": "My name is Alex. Nice to meet you.", "audioId": "dlg_a2_t2_ok", "correct": true, "replyEs": "¡Encantada, Alex! ¿De dónde eres?", "replyEn": "Pleased to meet you, Alex! Where are you from?", "replyAudioId": "dlg_a2_t2_reply"},
          {"id": "c2", "textEs": "Perdona, sigue todo recto.", "textEn": "Sorry, go straight ahead.", "audioId": "dlg_a2_t2_no1", "correct": false, "hintEn": "That gives directions. Share your name with Me llamo."},
          {"id": "c3", "textEs": "¡Hasta luego! Buen viaje.", "textEn": "See you later! Have a good trip.", "audioId": "dlg_a2_t2_no2", "correct": false, "hintEn": "Too soon to say goodbye! Introduce yourself first."},
        ]
      },
      {
        "id": "t3", "speaker": "friend", "speakerName": "Lucía",
        "promptEs": "¿De dónde eres?", "promptEn": "Where are you from?", "audioId": "dlg_a2_t3",
        "choices": [
          {"id": "c1", "textEs": "Soy de fuera y estoy aprendiendo.", "textEn": "I am from abroad and I am learning.", "audioId": "dlg_a2_t3_ok", "correct": true, "replyEs": "¡Qué bien! Hablas muy bien.", "replyEn": "How lovely! You speak very well.", "replyAudioId": "dlg_a2_t3_reply"},
          {"id": "c2", "textEs": "Prefiero pagar todo en efectivo.", "textEn": "I prefer to pay everything in cash.", "audioId": "dlg_a2_t3_no1", "correct": false, "hintEn": "That is how to pay in a shop. Lucía asked where you are from."},
          {"id": "c3", "textEs": "Quiero un café solo sin azúcar.", "textEn": "I want a black coffee without sugar.", "audioId": "dlg_a2_t3_no2", "correct": false, "hintEn": "That describes coffee. Look for Soy de."},
        ]
      },
      {
        "id": "t4", "speaker": "friend", "speakerName": "Lucía",
        "promptEs": "Bueno, me voy. ¡Nos vemos!", "promptEn": "Well, I am heading off. See you around!", "audioId": "dlg_a2_t4",
        "choices": [
          {"id": "c1", "textEs": "¡Hasta luego! ¡Que tengas buen día!", "textEn": "See you later! Have a lovely day!", "audioId": "dlg_a2_t4_ok", "correct": true, "replyEs": "¡Vale, hasta mañana!", "replyEn": "Great, see you tomorrow!", "replyAudioId": "dlg_a2_t4_reply"},
          {"id": "c2", "textEs": "Perdona, ¿cuánto cuesta este café?", "textEn": "Sorry, how much does this coffee cost?", "audioId": "dlg_a2_t4_no1", "correct": false, "hintEn": "Lucía is saying goodbye. Try Hasta luego."},
          {"id": "c3", "textEs": "Disculpa, ¿dónde está el baño?", "textEn": "Excuse me, where is the toilet?", "audioId": "dlg_a2_t4_no2", "correct": false, "hintEn": "Choose a friendly goodbye phrase."},
        ]
      },
    ]
  },
  {
    "id": "dlg_a3", "track": "adult", "unitId": "a3",
    "titleEn": "Ask for Help", "titleEs": "Pedir ayuda", "sceneArtId": "scene_help_street",
    "turns": [
      {
        "id": "t1", "speaker": "helper", "speakerName": "Hugo",
        "promptEs": "Hola, ¿necesitáis ayuda?", "promptEn": "Hello, do you both need help?", "audioId": "dlg_a3_t1",
        "choices": [
          {"id": "c1", "textEs": "Sí, por favor. ¿Dónde está la estación?", "textEn": "Yes, please. Where is the station?", "audioId": "dlg_a3_t1_ok", "correct": true, "replyEs": "Seguid todo recto y girad a la derecha.", "replyEn": "Go straight ahead and turn right.", "replyAudioId": "dlg_a3_t1_reply"},
          {"id": "c2", "textEs": "Un café con leche para llevar, gracias.", "textEn": "A coffee with milk to take away, thank you.", "audioId": "dlg_a3_t1_no1", "correct": false, "hintEn": "That is for ordering a drink. Ask for help or directions."},
          {"id": "c3", "textEs": "Buenas noches, que descanses mucho.", "textEn": "Good night, rest well.", "audioId": "dlg_a3_t1_no2", "correct": false, "hintEn": "That says good night. Try Sí, por favor."},
        ]
      },
      {
        "id": "t2", "speaker": "helper", "speakerName": "Hugo",
        "promptEs": "Seguid todo recto y girad a la derecha junto al parque.", "promptEn": "Go straight ahead and turn right next to the park.", "audioId": "dlg_a3_t2",
        "choices": [
          {"id": "c1", "textEs": "No entiendo. Más despacio, por favor.", "textEn": "I do not understand. Slower, please.", "audioId": "dlg_a3_t2_ok", "correct": true, "replyEs": "Perdonad. Todo recto, y luego a la derecha.", "replyEn": "Sorry. Straight ahead, and then to the right.", "replyAudioId": "dlg_a3_t2_reply"},
          {"id": "c2", "textEs": "Me gusta mucho el zumo de naranja.", "textEn": "I really like orange juice.", "audioId": "dlg_a3_t2_no1", "correct": false, "hintEn": "That talks about orange juice. Ask Hugo to slow down."},
          {"id": "c3", "textEs": "Perdona, ¿se puede pagar con tarjeta?", "textEn": "Excuse me, can you pay by card?", "audioId": "dlg_a3_t2_no2", "correct": false, "hintEn": "That is for paying. Ask for slower speech."},
        ]
      },
      {
        "id": "t3", "speaker": "helper", "speakerName": "Hugo",
        "promptEs": "Todo recto, y luego a la derecha. ¿Vale?", "promptEn": "Straight ahead, and then to the right. Okay?", "audioId": "dlg_a3_t3",
        "choices": [
          {"id": "c1", "textEs": "Vale, está bien. Muchas gracias.", "textEn": "Okay, that is fine. Thank you very much.", "audioId": "dlg_a3_t3_ok", "correct": true, "replyEs": "De nada. ¡Está muy cerca!", "replyEn": "You are welcome. It is very close!", "replyAudioId": "dlg_a3_t3_reply"},
          {"id": "c2", "textEs": "Un momento, por favor. Ahora voy.", "textEn": "One moment, please. I am coming now.", "audioId": "dlg_a3_t3_no1", "correct": false, "hintEn": "Try confirming that you understood with Vale, está bien."},
          {"id": "c3", "textEs": "Quisiera comprar esto, por favor.", "textEn": "I would like to buy this, please.", "audioId": "dlg_a3_t3_no2", "correct": false, "hintEn": "You are asking for directions, not shopping."},
        ]
      },
      {
        "id": "t4", "speaker": "helper", "speakerName": "Hugo",
        "promptEs": "¡Que tengáis buen viaje!", "promptEn": "Have a good trip (you all)!", "audioId": "dlg_a3_t4",
        "choices": [
          {"id": "c1", "textEs": "¡Gracias! Hasta luego.", "textEn": "Thank you! See you later.", "audioId": "dlg_a3_t4_ok", "correct": true, "replyEs": "¡Adiós, cuidaos mucho!", "replyEn": "Goodbye, take good care!", "replyAudioId": "dlg_a3_t4_reply"},
          {"id": "c2", "textEs": "Lo siento, no entiendo.", "textEn": "I am sorry, I do not understand.", "audioId": "dlg_a3_t4_no1", "correct": false, "hintEn": "No need to say sorry. Thank Hugo and wave goodbye."},
          {"id": "c3", "textEs": "¿Cómo se dice agua?", "textEn": "How do you say water?", "audioId": "dlg_a3_t4_no2", "correct": false, "hintEn": "That asks for a word. Thank Hugo and say goodbye."},
        ]
      },
    ]
  },
  {
    "id": "dlg_c1", "track": "child", "unitId": "c1",
    "titleEn": "Say Hello", "titleEs": "Decir ¡Hola!", "sceneArtId": "scene_hello_park",
    "turns": [
      {
        "id": "t1", "speaker": "child_friend", "speakerName": "Lola",
        "promptEs": "¡Hola! Buenos días.", "promptEn": "Hello! Good morning.", "audioId": "dlg_c1_t1",
        "choices": [
          {"id": "c1", "textEs": "¡Hola! Buenos días.", "textEn": "Hello! Good morning.", "audioId": "dlg_c1_t1_ok", "correct": true, "replyEs": "¿Estás feliz hoy?", "replyEn": "Are you happy today?", "replyAudioId": "dlg_c1_t1_reply"},
          {"id": "c2", "textEs": "¡Adiós! Hasta pronto.", "textEn": "Goodbye! See you soon.", "audioId": "dlg_c1_t1_no1", "correct": false, "hintEn": "Lola just arrived! Say ¡Hola! first."},
          {"id": "c3", "textEs": "Buenas noches, Lola.", "textEn": "Good night, Lola.", "audioId": "dlg_c1_t1_no2", "correct": false, "hintEn": "The sun is up. Listen for Buenos días."},
        ]
      },
      {
        "id": "t2", "speaker": "child_friend", "speakerName": "Lola",
        "promptEs": "¿Estás feliz hoy?", "promptEn": "Are you happy today?", "audioId": "dlg_c1_t2",
        "choices": [
          {"id": "c1", "textEs": "¡Sí! Estoy feliz.", "textEn": "Yes! I am happy.", "audioId": "dlg_c1_t2_ok", "correct": true, "replyEs": "¡Vale, qué bien! Yo también.", "replyEn": "Great, how lovely! Me too.", "replyAudioId": "dlg_c1_t2_reply"},
          {"id": "c2", "textEs": "Sí, por favor.", "textEn": "Yes, please.", "audioId": "dlg_c1_t2_no1", "correct": false, "hintEn": "Listen for feliz (happy) and try ¡Sí! Estoy feliz."},
          {"id": "c3", "textEs": "No, tengo sueño.", "textEn": "No, I am sleepy.", "audioId": "dlg_c1_t2_no2", "correct": false, "hintEn": "That means sleepy. Pick the happy smile."},
        ]
      },
      {
        "id": "t3", "speaker": "child_friend", "speakerName": "Lola",
        "promptEs": "Toma una flor. ¡Es para ti!", "promptEn": "Take a flower. It is for you!", "audioId": "dlg_c1_t3",
        "choices": [
          {"id": "c1", "textEs": "¡Gracias! ¡Adiós!", "textEn": "Thank you! Goodbye!", "audioId": "dlg_c1_t3_ok", "correct": true, "replyEs": "¡Adiós! ¡Hasta pronto!", "replyEn": "Goodbye! See you soon!", "replyAudioId": "dlg_c1_t3_reply"},
          {"id": "c2", "textEs": "No, ahora no quiero.", "textEn": "No, I do not want it now.", "audioId": "dlg_c1_t3_no1", "correct": false, "hintEn": "Try the magic thank-you word: ¡Gracias!"},
          {"id": "c3", "textEs": "¡Hola! Buenos días.", "textEn": "Hello! Good morning.", "audioId": "dlg_c1_t3_no2", "correct": false, "hintEn": "Say thank you when someone gives you a gift."},
        ]
      },
    ]
  },
  {
    "id": "dlg_c3", "track": "child", "unitId": "c3",
    "titleEn": "At the Zoo", "titleEs": "En el zoológico", "sceneArtId": "scene_zoo",
    "turns": [
      {
        "id": "t1", "speaker": "keeper", "speakerName": "Diego",
        "promptEs": "¡Mira! ¿Qué animal es amarillo y ruge?", "promptEn": "Look! Which animal is yellow and roars?", "audioId": "dlg_c3_t1",
        "choices": [
          {"id": "c1", "textEs": "El león.", "textEn": "The lion.", "audioId": "dlg_c3_t1_ok", "correct": true, "replyEs": "¡Sí! ¡El león es grande!", "replyEn": "Yes! The lion is big!", "replyAudioId": "dlg_c3_t1_reply"},
          {"id": "c2", "textEs": "El pez.", "textEn": "The fish.", "audioId": "dlg_c3_t1_no1", "correct": false, "hintEn": "A fish swims quietly. Listen for the animal that roars."},
          {"id": "c3", "textEs": "La rana.", "textEn": "The frog.", "audioId": "dlg_c3_t1_no2", "correct": false, "hintEn": "A frog is green and hops. Try el león."},
        ]
      },
      {
        "id": "t2", "speaker": "keeper", "speakerName": "Diego",
        "promptEs": "¿Quién es verde y salta junto al agua?", "promptEn": "Who is green and hops by the water?", "audioId": "dlg_c3_t2",
        "choices": [
          {"id": "c1", "textEs": "La rana.", "textEn": "The frog.", "audioId": "dlg_c3_t2_ok", "correct": true, "replyEs": "¡Genial! La rana verde.", "replyEn": "Brilliant! The green frog.", "replyAudioId": "dlg_c3_t2_reply"},
          {"id": "c2", "textEs": "El oso.", "textEn": "The bear.", "audioId": "dlg_c3_t2_no1", "correct": false, "hintEn": "Look for the small green jumper: la rana."},
          {"id": "c3", "textEs": "El gato.", "textEn": "The cat.", "audioId": "dlg_c3_t2_no2", "correct": false, "hintEn": "A cat says meow. Try la rana."},
        ]
      },
      {
        "id": "t3", "speaker": "keeper", "speakerName": "Diego",
        "promptEs": "¿Cuál es blanco y negro y camina sobre el hielo?", "promptEn": "Which one is black and white and walks on ice?", "audioId": "dlg_c3_t3",
        "choices": [
          {"id": "c1", "textEs": "El pingüino.", "textEn": "The penguin.", "audioId": "dlg_c3_t3_ok", "correct": true, "replyEs": "¡Sí! El pingüino nada muy rápido.", "replyEn": "Yes! The penguin swims very fast.", "replyAudioId": "dlg_c3_t3_reply"},
          {"id": "c2", "textEs": "El delfín.", "textEn": "The dolphin.", "audioId": "dlg_c3_t3_no1", "correct": false, "hintEn": "A dolphin swims in the sea, not on ice. Try el pingüino."},
          {"id": "c3", "textEs": "El perro.", "textEn": "The dog.", "audioId": "dlg_c3_t3_no2", "correct": false, "hintEn": "Try the black and white bird: el pingüino."},
        ]
      },
      {
        "id": "t4", "speaker": "keeper", "speakerName": "Diego",
        "promptEs": "¿Qué animal dice guau guau?", "promptEn": "Which animal says woof woof?", "audioId": "dlg_c3_t4",
        "choices": [
          {"id": "c1", "textEs": "El perro.", "textEn": "The dog.", "audioId": "dlg_c3_t4_ok", "correct": true, "replyEs": "¡Muy bien! El perro feliz.", "replyEn": "Well done! The happy dog.", "replyAudioId": "dlg_c3_t4_reply"},
          {"id": "c2", "textEs": "El pájaro.", "textEn": "The bird.", "audioId": "dlg_c3_t4_no1", "correct": false, "hintEn": "A bird sings in the sky. Try el perro with rolled rr."},
          {"id": "c3", "textEs": "El delfín.", "textEn": "The dolphin.", "audioId": "dlg_c3_t4_no2", "correct": false, "hintEn": "A dolphin lives in the sea. Pick the barking friend."},
        ]
      },
    ]
  },
  {
    "id": "dlg_c4", "track": "child", "unitId": "c4",
    "titleEn": "Snack Time", "titleEs": "Hora de la merienda", "sceneArtId": "scene_snack_table",
    "turns": [
      {
        "id": "t1", "speaker": "parent", "speakerName": "Mamá",
        "promptEs": "¿Qué fruta quieres hoy?", "promptEn": "Which fruit do you want today?", "audioId": "dlg_c4_t1",
        "choices": [
          {"id": "c1", "textEs": "La manzana, por favor.", "textEn": "The apple, please.", "audioId": "dlg_c4_t1_ok", "correct": true, "replyEs": "¡Qué rica! Aquí tienes una manzana roja.", "replyEn": "How yummy! Here is a red apple.", "replyAudioId": "dlg_c4_t1_reply"},
          {"id": "c2", "textEs": "No, tengo mucho sueño.", "textEn": "No, I am very sleepy.", "audioId": "dlg_c4_t1_no1", "correct": false, "hintEn": "Listen for a fruit to eat, like la manzana."},
          {"id": "c3", "textEs": "El león del zoológico.", "textEn": "The lion from the zoo.", "audioId": "dlg_c4_t1_no2", "correct": false, "hintEn": "A lion is at the zoo, not in the fruit bowl."},
        ]
      },
      {
        "id": "t2", "speaker": "parent", "speakerName": "Mamá",
        "promptEs": "¿Quieres leche o zumo?", "promptEn": "Do you want milk or juice?", "audioId": "dlg_c4_t2",
        "choices": [
          {"id": "c1", "textEs": "Un zumo de naranja, por favor.", "textEn": "An orange juice, please.", "audioId": "dlg_c4_t2_ok", "correct": true, "replyEs": "¡Vale! Zumo fresquito para ti.", "replyEn": "Okay! Nice cool juice for you.", "replyAudioId": "dlg_c4_t2_reply"},
          {"id": "c2", "textEs": "Un poco de queso, por favor.", "textEn": "A little cheese, please.", "audioId": "dlg_c4_t2_no1", "correct": false, "hintEn": "Cheese is food. Pick a drink: leche or zumo."},
          {"id": "c3", "textEs": "Un poco de pan, por favor.", "textEn": "A little bread, please.", "audioId": "dlg_c4_t2_no2", "correct": false, "hintEn": "Bread is to eat. Pick a drink."},
        ]
      },
      {
        "id": "t3", "speaker": "parent", "speakerName": "Mamá",
        "promptEs": "¿Y de postre? ¿Helado?", "promptEn": "And for dessert? Ice cream?", "audioId": "dlg_c4_t3",
        "choices": [
          {"id": "c1", "textEs": "¡Sí! Me gusta el helado. ¡Gracias!", "textEn": "Yes! I like ice cream. Thank you!", "audioId": "dlg_c4_t3_ok", "correct": true, "replyEs": "¡Buen provecho!", "replyEn": "Enjoy your treat!", "replyAudioId": "dlg_c4_t3_reply"},
          {"id": "c2", "textEs": "¡No, gracias! ¡Adiós, hasta luego!", "textEn": "No, thank you! Goodbye, see you later!", "audioId": "dlg_c4_t3_no1", "correct": false, "hintEn": "Say yes to the ice cream with ¡Sí! Me gusta el helado."},
          {"id": "c3", "textEs": "¡Quiero una piña grande, mamá!", "textEn": "I want a big pineapple, mum!", "audioId": "dlg_c4_t3_no2", "correct": false, "hintEn": "Mamá asked about ice cream. Tap the ice cream answer."},
        ]
      },
    ]
  },
]);

export const PATTERN_NOTES = deepFreeze([
  {"id": "gender_o_a", "titleEn": "Blue el and Rose la", "summaryEn": "Most words ending in -o are blue (el / un). Most ending in -a are rose (la / una).", "examples": [{"es": "el gato", "en": "the cat", "highlight": "o", "gender": "m"}, {"es": "el queso", "en": "the cheese", "highlight": "o", "gender": "m"}, {"es": "la manzana", "en": "the apple", "highlight": "a", "gender": "f"}, {"es": "la luna", "en": "the moon", "highlight": "a", "gender": "f"}], "tipEn": "Keep an eye on five friendly exceptions: el día, el mapa, el problema, la mano, and el agua (still rose/feminine)."},
  {"id": "verb_tiles", "titleEn": "Power Verb Tiles", "summaryEn": "Swap the last tile to change who does the action. Spain also uses vosotros for friendly \"you all\".", "tileGroups": [{"label": "habl- (speak)", "stem": "habl", "endings": [{"tag": "I", "end": "o", "full": "hablo"}, {"tag": "you", "end": "as", "full": "hablas"}, {"tag": "he/she", "end": "a", "full": "habla"}, {"tag": "you all (ES)", "end": "áis", "full": "habláis"}]}, {"label": "com- (eat)", "stem": "com", "endings": [{"tag": "I", "end": "o", "full": "como"}, {"tag": "you", "end": "es", "full": "comes"}, {"tag": "he/she", "end": "e", "full": "come"}, {"tag": "you all (ES)", "end": "éis", "full": "coméis"}]}, {"label": "viv- (live)", "stem": "viv", "endings": [{"tag": "I", "end": "o", "full": "vivo"}, {"tag": "you", "end": "es", "full": "vives"}, {"tag": "he/she", "end": "e", "full": "vive"}, {"tag": "you all (ES)", "end": "ís", "full": "vivís"}]}], "examples": [{"es": "quiero", "en": "I want", "highlight": "o", "gender": null}, {"es": "tengo", "en": "I have", "highlight": "o", "gender": null}, {"es": "voy a", "en": "I am going to", "highlight": "voy a", "gender": null}, {"es": "puedo", "en": "I can", "highlight": "o", "gender": null}], "tipEn": "In Spanish, b and v share the same soft b sound (vivo sounds like BEE-boh). Pair any power starter with a drink, place, or action word to build real sentences right away."},
  {"id": "cognate_cion", "titleEn": "English -tion becomes -ción", "summaryEn": "Spot hundreds of Spanish words in seconds: -tion flips into -ción and is almost always rose (la).", "examples": [{"es": "la estación", "en": "the station", "highlight": "ción", "gender": "f"}, {"es": "la nación", "en": "the nation", "highlight": "ción", "gender": "f"}, {"es": "la canción", "en": "the song", "highlight": "ción", "gender": "f"}], "tipEn": "In Spain, -ción has a soft th sound (ehs-tah-THYOHN). For booking, Spain prefers la reserva (Latin America: la reservación)."},
  {"id": "cognate_dad", "titleEn": "English -ty becomes -dad", "summaryEn": "Many English -ty words become Spanish -dad, and they are almost always rose (la).", "examples": [{"es": "la ciudad", "en": "the city", "highlight": "dad", "gender": "f"}, {"es": "la universidad", "en": "the university", "highlight": "dad", "gender": "f"}, {"es": "la actividad", "en": "the activity", "highlight": "dad", "gender": "f"}], "tipEn": "Ends in -d with no beat mark, so put the beat right on -DAD."},
  {"id": "cognate_mente", "titleEn": "English -ly becomes -mente", "summaryEn": "Add -mente to a describing word to match English -ly.", "examples": [{"es": "perfectamente", "en": "perfectly", "highlight": "mente", "gender": null}, {"es": "naturalmente", "en": "naturally", "highlight": "mente", "gender": null}, {"es": "normalmente", "en": "normally", "highlight": "mente", "gender": null}], "tipEn": "Say the word smoothly and land your main beat on -MEN-te."},
  {"id": "cognate_al", "titleEn": "Same-Spelling -al Twins", "summaryEn": "Dozens of -al words look almost identical in English and Spanish. Just give the last beat a lift.", "examples": [{"es": "animal", "en": "animal", "highlight": "al", "gender": "m"}, {"es": "hospital", "en": "hospital", "highlight": "al", "gender": "m"}, {"es": "local", "en": "local", "highlight": "al", "gender": null}], "tipEn": "Remember the silent h in hospital: ohs-pee-TAHL."},
  {"id": "accent_beat", "titleEn": "The Beat Mark (á é í ó ú)", "summaryEn": "A tiny slanted mark tells you exactly which beat gets louder.", "examples": [{"es": "ma-rrón", "en": "brown", "highlight": "rrón", "gender": null}, {"es": "ca-fé", "en": "coffee", "highlight": "fé", "gender": null}, {"es": "pá-ja-ro", "en": "bird", "highlight": "pá", "gender": null}, {"es": "te-lé-fo-no", "en": "phone", "highlight": "lé", "gender": null}], "tipEn": "No mark? Words ending in n, s, or a vowel lift the second-to-last beat; all others lift the last beat."},
]);

export const TOO_ALIKE = deepFreeze([
  ["c1_buenos_dias", "c1_buenas_noches"], ["c1_por_favor", "c1_gracias"], ["c1_si", "c1_no"], ["c2_rojo", "c2_rosa"],
  ["c2_rojo", "c2_naranja"], ["c2_morado", "c2_rosa"], ["c2_blanco", "c2_negro"], ["c2_marron", "c2_negro"],
  ["c3_el_perro", "c3_el_gato"], ["c3_el_leon", "c3_el_gato"], ["c3_el_perro", "c3_el_oso"], ["c3_el_pez", "c3_el_delfin"],
  ["c3_el_pajaro", "c3_el_pinguino"], ["c4_el_helado", "c4_me_gusta_el_helado"], ["c4_la_manzana", "c4_la_fresa"], ["c4_la_leche", "c4_el_agua"],
  ["c4_el_pan", "c4_el_queso"], ["c5_la_mama", "c5_el_papa"], ["c5_el_hermano", "c5_la_hermana"], ["c5_la_abuela", "c5_el_abuelo"],
  ["c5_seis", "c5_siete"], ["c5_cinco", "c5_siete"], ["c5_uno", "c5_ocho"], ["c5_dos", "c5_tres"],
  ["c5_cuatro", "c5_cinco"], ["c6_el_sol", "c6_la_luna"], ["c6_la_luna", "c6_la_estrella"], ["c6_el_arbol", "c6_la_flor"],
  ["c6_la_mano", "c6_el_pie"], ["c6_el_ojo", "c6_la_boca"], ["a1_para_llevar", "a1_para_tomar_aqui"], ["a1_con_hielo", "a1_caliente"],
  ["a1_cafe_con_leche", "a1_leche_condensada"], ["a1_cuanto_cuesta", "a1_la_cuenta"], ["a2_hasta_manana", "a2_hasta_luego"], ["a2_disculpa", "a2_perdon"],
  ["a2_hola_como_estas", "a2_muy_bien_gracias"], ["a3_no_entiendo", "a3_necesito_ayuda"], ["a3_mas_despacio", "a3_puede_repetir"], ["a3_lo_siento", "a3_esta_bien"],
  ["a4_aceptan_tarjeta", "a4_en_efectivo"], ["a4_hoy", "a4_manana"], ["a4_veinte", "a4_cincuenta"], ["a5_a_la_derecha", "a5_a_la_izquierda"],
  ["a5_a_la_derecha", "a5_todo_recto"], ["a5_la_estacion", "a5_el_aeropuerto"], ["a6_quiero", "a6_puedo"], ["a6_la_nacion", "a6_la_ciudad"],
  ["c1_hola", "a2_hola_como_estas"], ["c1_buenos_dias", "a2_que_buen_dia"], ["c4_la_leche", "a1_leche_condensada"], ["c6_la_mano", "c4_el_agua"],
  ["a2_hasta_manana", "a4_manana"], ["a2_perdon", "a3_lo_siento"], ["a3_esta_bien", "a5_esta_cerca"], ["a5_la_estacion", "a6_la_nacion"],
  ["a5_el_mapa", "a6_el_problema"], ["c1_si", "a3_claro_que_si"], ["c1_por_favor", "a1_la_cuenta"], ["ph_c", "ph_qu"],
  ["ph_c", "ph_z"], ["ph_j", "ph_g"], ["ph_ll", "ph_i"], ["ph_h", "ph_j"],
]);
