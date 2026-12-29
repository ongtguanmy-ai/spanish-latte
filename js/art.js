// Spanish Latte inline SVG art library & pictures/manifest.json upgrade hook.
// Pure ES module, Node-importable. Zero external URLs, zero leading-slash paths, zero em-dashes.
// Target dialect context: Spain Spanish (es-ES). Palette matches style.css.

const C = Object.freeze({
  crema: '#FAF3E8',
  cream: '#FFFDF8',
  latte: '#F3EADC',
  latteMid: '#E9DCC8',
  latteDark: '#C9AD8D',
  ink: '#2B1B12',
  inkSoft: '#634B3E',
  cinnamon: '#B84724',
  cinnamonDeep: '#9B3A1B',
  terracotta: '#D46A43',
  terraLight: '#EBA68A',
  terraSoft: '#F9EBE5',
  cobalt: '#1F5E8C',
  cobaltLight: '#7DB2D6',
  cobaltSoft: '#EAF3F9',
  rose: '#A83B4A',
  roseLight: '#E298A3',
  roseSoft: '#FBECEF',
  sage: '#2F6B48',
  sageLight: '#75B08B',
  sageSoft: '#EBF4EE',
  caramel: '#D49A2A',
  caramelDark: '#B87A14',
  caramelSoft: '#FBF2E1',
  sun: '#F2C14E',
  plum: '#6E4A7A',
  plumLight: '#B08BBF',
  plumSoft: '#F4EEF6',
  espresso: '#4A2C1D',
  choco: '#7A4C2E',
  ice: '#CBE7F6',
  red: '#C93F36',
  orange: '#DF7A2E',
  yellow: '#F1C646',
  green: '#3C8A57',
  blue: '#2B72AA',
  purple: '#7B508C',
  pink: '#E4899D',
  black: '#241D1A',
  skin1: '#F3C7A6',
  skin2: '#DA9E72',
  skin3: '#A97049',
  cheek: '#EA9D97',
  grey: '#9B8F85',
  greyLight: '#DCD4CB',
  silver: '#CFD1D4',
});

const COUNT_IDS = new Set([
  'count_1', 'count_2', 'count_3', 'count_4', 'count_5',
  'count_6', 'count_7', 'count_8', 'count_9', 'count_10',
]);

const VALID_IMAGE_EXT = /\.(?:png|webp|jpe?g|avif)$/i;
const MANIFEST_URL = 'pictures/manifest.json';

let pictureItems = Object.create(null);
const failedUrls = new Set();
let errorListenerInstalled = false;

function escapeAttr(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/'/g, '&#39;');
}

function isSafeRelativePictureUrl(rawUrl) {
  if (typeof rawUrl !== 'string') return false;
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.startsWith('/') || trimmed.startsWith('\\')) return false;
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) return false;
  if (trimmed.includes('..') || trimmed.includes('\\') || trimmed.includes('?') || trimmed.includes('#')) return false;
  if (!trimmed.startsWith('pictures/')) return false;
  const rest = trimmed.slice('pictures/'.length);
  if (!rest || rest.startsWith('/')) return false;
  return VALID_IMAGE_EXT.test(rest);
}

// ---------- Compact storybook vector primitives (no <defs> IDs, safe for multi-instance DOM) ----------

const halo = (fill, rx = 48, ry = 46, cx = 60, cy = 62) =>
  `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="${fill}"/>`;

const gShadow = (cx = 60, cy = 98, rx = 28, ry = 6, op = 0.1) =>
  `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="${C.ink}" fill-opacity="${op}"/>`;

const spark = (cx, cy, s = 5, fill = C.sun) =>
  `<path d="M${cx} ${cy - s}Q${cx} ${cy} ${cx + s} ${cy}Q${cx} ${cy} ${cx} ${cy + s}Q${cx} ${cy} ${cx - s} ${cy}Q${cx} ${cy} ${cx} ${cy - s}Z" fill="${fill}" stroke="${C.ink}" stroke-width="1.6"/>`;

const steam = (xs, yBottom, h = 18, color = C.caramelDark) =>
  xs.map((x, i) => {
    const d = i % 2 === 0 ? 4 : -4;
    return `<path d="M${x} ${yBottom}C${x - d} ${yBottom - h * 0.35} ${x + d} ${yBottom - h * 0.65} ${x} ${yBottom - h}" fill="none" stroke="${color}" stroke-width="2.6" stroke-linecap="round"/>`;
  }).join('');

const heart = (cx, cy, s = 10, fill = C.rose, sw = 2.4) =>
  `<path d="M${cx} ${cy + s * 0.78}C${cx - s * 1.15} ${cy + s * 0.08} ${cx - s * 1.05} ${cy - s * 0.92} ${cx} ${cy - s * 0.28}C${cx + s * 1.05} ${cy - s * 0.92} ${cx + s * 1.15} ${cy + s * 0.08} ${cx} ${cy + s * 0.78}Z" fill="${fill}"${sw > 0 ? ` stroke="${C.ink}" stroke-width="${sw}"` : ''}/>`;

const leaf = (x, y, rx, ry, rot = 0, fill = C.sageLight) =>
  `<g transform="translate(${x} ${y}) rotate(${rot})"><ellipse cx="0" cy="0" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${C.ink}" stroke-width="2.3"/><line x1="${-rx * 0.7}" y1="0" x2="${rx * 0.7}" y2="0" stroke="${C.ink}" stroke-width="1.6"/></g>`;

const bubble = (x, y, w, h, tx, ty, fill = C.cream, stroke = C.ink, sw = 2.8) =>
  `<path d="M${x + 12} ${y}H${x + w - 12}Q${x + w} ${y} ${x + w} ${y + 12}V${y + h - 12}Q${x + w} ${y + h} ${x + w - 12} ${y + h}H${tx + 6}L${tx} ${ty}L${tx - 4} ${y + h}H${x + 12}Q${x} ${y + h} ${x} ${y + h - 12}V${y + 12}Q${x} ${y} ${x + 12} ${y}Z" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;

const eyeDot = (cx, cy, r = 2.8) =>
  `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${C.ink}"/><circle cx="${cx - r * 0.3}" cy="${cy - r * 0.35}" r="${Math.max(0.8, r * 0.32)}" fill="${C.cream}"/>`;

const cupBase = ({ cx = 56, cy = 66, w = 48, h = 34, fill = C.cream, rim = C.cinnamon, handleRight = true, latteHeart = true } = {}) => {
  const x = cx - w / 2;
  const y = cy - h / 2;
  const hx = handleRight ? x + w : x;
  const hdir = handleRight ? 1 : -1;
  return [
    `<ellipse cx="${cx}" cy="${y + h + 4}" rx="${w * 0.78}" ry="7.5" fill="${C.latte}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M${hx} ${y + 7}C${hx + 18 * hdir} ${y + 5} ${hx + 18 * hdir} ${y + h - 9} ${hx} ${y + h - 8}" fill="none" stroke="${C.ink}" stroke-width="6.5"/>`,
    `<path d="M${hx} ${y + 7}C${hx + 18 * hdir} ${y + 5} ${hx + 18 * hdir} ${y + h - 9} ${hx} ${y + h - 8}" fill="none" stroke="${fill}" stroke-width="2.8"/>`,
    `<path d="M${x} ${y}H${x + w}L${x + w - 4} ${y + h - 9}Q${cx} ${y + h + 5} ${x + 4} ${y + h - 9}Z" fill="${fill}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M${x + 6} ${y + 11}L${x + 8} ${y + h - 13}" stroke="${C.latteMid}" stroke-width="3" opacity="0.7"/>`,
    `<ellipse cx="${cx}" cy="${y}" rx="${w / 2}" ry="7.5" fill="${rim}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<ellipse cx="${cx}" cy="${y}" rx="${w / 2 - 4}" ry="4.8" fill="${C.caramel}"/>`,
    latteHeart ? heart(cx, y + 0.5, 4.6, C.cream, 0) : '',
  ].join('');
};

const paintSplash = (mainFill, lightFill, accentSvg) => [
  halo(C.latte, 48, 46, 60, 62),
  gShadow(60, 96, 32, 6),
  `<path d="M58 20C68 18 76 28 84 26C95 24 98 37 91 45C100 52 99 68 89 72C94 82 86 92 75 88C68 96 52 95 46 87C34 92 25 83 29 72C19 67 21 51 30 46C22 36 30 24 41 28C47 22 51 21 58 20Z" fill="${mainFill}" stroke="${C.ink}" stroke-width="3.2"/>`,
  `<circle cx="96" cy="24" r="5" fill="${mainFill}" stroke="${C.ink}" stroke-width="2.5"/>`,
  `<circle cx="23" cy="84" r="4" fill="${mainFill}" stroke="${C.ink}" stroke-width="2.4"/>`,
  `<path d="M36 42C41 33 52 30 61 32" fill="none" stroke="${lightFill}" stroke-width="5" opacity="0.85"/>`,
  `<circle cx="43" cy="54" r="3" fill="${lightFill}" opacity="0.8"/>`,
  accentSvg,
].join('');

const countDotCoords = {
  1: [[60, 62]],
  2: [[42, 62], [78, 62]],
  3: [[60, 42], [40, 76], [80, 76]],
  4: [[42, 44], [78, 44], [42, 80], [78, 80]],
  5: [[38, 40], [82, 40], [60, 62], [38, 84], [82, 84]],
  6: [[36, 46], [60, 46], [84, 46], [36, 78], [60, 78], [84, 78]],
  7: [[27, 48], [49, 48], [71, 48], [93, 48], [38, 78], [60, 78], [82, 78]],
  8: [[27, 46], [49, 46], [71, 46], [93, 46], [27, 78], [49, 78], [71, 78], [93, 78]],
  9: [[35, 36], [60, 36], [85, 36], [35, 62], [60, 62], [85, 62], [35, 88], [60, 88], [85, 88]],
  10: [[24, 48], [42, 48], [60, 48], [78, 48], [96, 48], [24, 76], [42, 76], [60, 76], [78, 76], [96, 76]],
};

const countPalette = [
  C.cinnamon, C.cobalt, C.sage, C.caramel, C.rose,
  C.plum, C.terracotta, C.cobalt, C.cinnamon, C.sage,
];

function drawCount(n) {
  const coords = countDotCoords[n];
  const r = n <= 2 ? 15 : n <= 5 ? 12.5 : n <= 6 ? 11 : n <= 8 ? 9.5 : n === 9 ? 10 : 7.8;
  const fill = countPalette[n - 1];
  const bgTint = n % 2 === 0 ? C.cobaltSoft : C.caramelSoft;
  const dots = coords.map(([x, y]) =>
    `<circle class="count-dot" cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${C.ink}" stroke-width="2.6"/>`
  ).join('');
  const glints = coords.map(([x, y]) =>
    `<path d="M${(x - r * 0.42).toFixed(1)} ${(y - r * 0.16).toFixed(1)}A${(r * 0.48).toFixed(1)} ${(r * 0.48).toFixed(1)} 0 0 1 ${(x + r * 0.08).toFixed(1)} ${(y - r * 0.5).toFixed(1)}" fill="none" stroke="${C.cream}" stroke-width="2.2" opacity="0.82"/>`
  ).join('');
  return [
    `<rect x="10" y="16" width="100" height="92" rx="26" fill="${bgTint}" stroke="${C.latteDark}" stroke-width="2.2"/>`,
    dots,
    glints,
  ].join('');
}

const phBadge = (letter, bg, fg, subSvg, mouthSvg = '') => [
  halo(bg, 48, 46, 60, 62),
  gShadow(60, 98, 28, 5.5),
  `<rect x="18" y="20" width="52" height="52" rx="16" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
  `<text x="44" y="${letter.length > 1 ? 54 : 57}" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="${letter.length > 1 ? 23 : 33}" fill="${fg}">${letter}</text>`,
  mouthSvg,
  subSvg,
].join('');

// Mini helper for stylized person portraits (Family & Greetings)
function personBust({ skin = C.skin1, shirt = C.cobalt, hair = C.espresso, hairBack = '', hairFront = '', collar = C.cream, glasses = false, moustache = false, cheeks = true, cap = '' } = {}) {
  return [
    gShadow(60, 102, 29, 5),
    hairBack,
    `<path d="M26 100C26 78 40 70 60 70C80 70 94 78 94 100Z" fill="${shirt}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M50 70L60 80L70 70" fill="${collar}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="52" y="61" width="16" height="12" rx="5" fill="${skin}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="38" cy="48" r="5.5" fill="${skin}" stroke="${C.ink}" stroke-width="2.5"/>`,
    `<circle cx="82" cy="48" r="5.5" fill="${skin}" stroke="${C.ink}" stroke-width="2.5"/>`,
    `<circle cx="60" cy="47" r="21" fill="${skin}" stroke="${C.ink}" stroke-width="3"/>`,
    hairFront,
    cap,
    eyeDot(52, 47, 2.7),
    eyeDot(68, 47, 2.7),
    glasses ? `<g fill="none" stroke="${C.ink}" stroke-width="2.2"><circle cx="51" cy="47" r="6.8"/><circle cx="69" cy="47" r="6.8"/><line x1="57.8" y1="47" x2="62.2" y2="47"/></g>` : '',
    cheeks ? `<ellipse cx="45" cy="54" rx="4" ry="2.4" fill="${C.cheek}" opacity="0.65"/><ellipse cx="75" cy="54" rx="4" ry="2.4" fill="${C.cheek}" opacity="0.65"/>` : '',
    moustache ? `<path d="M51 55Q56 51 60 55Q64 51 69 55Q65 59 60 57Q55 59 51 55Z" fill="${hair}" stroke="${C.ink}" stroke-width="1.6"/>` : '',
    `<path d="M53 ${moustache ? 60 : 57}Q60 ${moustache ? 65 : 63} 67 ${moustache ? 60 : 57}" fill="none" stroke="${C.ink}" stroke-width="2.5"/>`,
  ].join('');
}

// ---------- Complete 160-item Spanish Latte Artwork Registry ----------

const ART = {
  // === Brand & Sound Hub (2) ===
  logo_latte: () => [
    halo(C.caramelSoft, 48, 48, 60, 62),
    steam([44, 57, 70], 37, 15, C.caramelDark),
    gShadow(60, 96, 36, 5.5),
    `<ellipse cx="57" cy="86" rx="35" ry="9" fill="${C.latte}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M82 55C101 53 101 79 80 79" fill="none" stroke="${C.ink}" stroke-width="7.5"/>`,
    `<path d="M82 55C101 53 101 79 80 79" fill="none" stroke="${C.cream}" stroke-width="3.2"/>`,
    `<path d="M30 49H84L79 79Q57 91 35 79Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M32 61Q57 70 82 61L80 71Q57 80 34 71Z" fill="${C.terracotta}" opacity="0.9"/>`,
    `<path d="M37 56L39 74" stroke="${C.latteMid}" stroke-width="2.8" opacity="0.65"/>`,
    `<ellipse cx="57" cy="49" rx="27" ry="8.5" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="3"/>`,
    `<ellipse cx="57" cy="49" rx="22" ry="5.5" fill="${C.caramel}"/>`,
    heart(57, 49.5, 5.2, C.cream, 0),
    `<path d="M23 93L41 99" stroke="${C.choco}" stroke-width="5.2" stroke-linecap="round"/>`,
    `<path d="M23 93L41 99" stroke="${C.ink}" stroke-width="1.3" stroke-linecap="round"/>`,
    `<ellipse cx="90" cy="94" rx="6" ry="3.8" transform="rotate(-18 90 94)" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  unit_sound: () => [
    halo(C.cobaltSoft, 48, 46, 60, 62),
    gShadow(60, 96, 26, 5),
    `<path d="M28 50H42L60 34V86L42 70H28Q22 70 22 64V56Q22 50 28 50Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M29 55H40" stroke="${C.terraLight}" stroke-width="3"/>`,
    `<path d="M70 48Q79 60 70 72" fill="none" stroke="${C.cobalt}" stroke-width="4"/>`,
    `<path d="M79 40Q93 60 79 80" fill="none" stroke="${C.caramel}" stroke-width="4"/>`,
    `<path d="M88 32Q106 60 88 88" fill="none" stroke="${C.sage}" stroke-width="4"/>`,
    `<circle cx="48" cy="30" r="4.5" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M52 30V18L62 21" fill="none" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  // === Unit Covers (12) ===
  unit_c1: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 26, 5),
    `<circle cx="52" cy="58" r="24" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    eyeDot(44, 54, 2.8), eyeDot(60, 54, 2.8),
    `<ellipse cx="38" cy="62" rx="4.5" ry="2.5" fill="${C.cheek}" opacity="0.7"/>`,
    `<ellipse cx="66" cy="62" rx="4.5" ry="2.5" fill="${C.cheek}" opacity="0.7"/>`,
    `<path d="M43 63Q52 72 61 63" fill="none" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M78 65V42Q78 38 82 38Q86 38 86 42V54L89 40Q90 36 93 37Q96 38 95 42L91 58L97 48Q100 45 103 48Q104 51 101 55L90 73Q84 82 76 78Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M98 30Q103 34 103 40M72 30Q67 34 67 40" fill="none" stroke="${C.cinnamon}" stroke-width="2.4"/>`,
  ].join(''),

  unit_c2: () => [
    halo(C.cobaltSoft),
    `<path d="M18 78A42 42 0 0 1 102 78" fill="none" stroke="${C.ink}" stroke-width="28"/>`,
    `<path d="M18 78A42 42 0 0 1 102 78" fill="none" stroke="${C.red}" stroke-width="22"/>`,
    `<path d="M26 78A34 34 0 0 1 94 78" fill="none" stroke="${C.yellow}" stroke-width="14"/>`,
    `<path d="M34 78A26 26 0 0 1 86 78" fill="none" stroke="${C.green}" stroke-width="10"/>`,
    `<path d="M41 78A19 19 0 0 1 79 78" fill="none" stroke="${C.blue}" stroke-width="7"/>`,
    `<path d="M12 80Q14 68 26 70Q32 62 42 70Q48 73 45 83H14Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M74 83Q72 72 82 70Q89 62 98 70Q107 71 106 83Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.6"/>`,
    spark(60, 22, 5, C.sun),
  ].join(''),

  unit_c3: () => [
    halo(C.sageSoft),
    gShadow(60, 97, 30, 5),
    `<circle cx="38" cy="40" r="10" fill="${C.caramel}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="82" cy="40" r="10" fill="${C.caramel}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M60 22C80 22 93 34 94 52C95 72 81 86 60 86C39 86 25 72 26 52C27 34 40 22 60 22Z" fill="${C.orange}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="57" r="21" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.8"/>`,
    eyeDot(51, 53, 2.8), eyeDot(69, 53, 2.8),
    `<path d="M56 60H64L60 65Z" fill="${C.ink}"/>`,
    `<path d="M54 67Q60 72 66 67" fill="none" stroke="${C.ink}" stroke-width="2.4"/>`,
    leaf(24, 88, 12, 5.5, -28, C.sageLight),
    leaf(96, 88, 12, 5.5, 28, C.sageLight),
  ].join(''),

  unit_c4: () => [
    halo(C.roseSoft),
    gShadow(60, 95, 32, 6),
    `<circle cx="42" cy="48" r="14" fill="${C.red}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M42 35Q44 27 49 26" fill="none" stroke="${C.choco}" stroke-width="2.8"/>`,
    `<path d="M62 28C80 31 89 44 83 56C77 56 64 47 62 28Z" fill="${C.yellow}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M52 54L60 40L68 54Z" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="76" cy="56" r="11" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M22 58H98L90 90H30Z" fill="${C.latteDark}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="25" y1="69" x2="95" y2="69" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<line x1="28" y1="80" x2="92" y2="80" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="19" y="54" width="82" height="9" rx="4.5" fill="${C.caramel}" stroke="${C.ink}" stroke-width="2.8"/>`,
  ].join(''),

  unit_c5: () => [
    halo(C.plumSoft),
    gShadow(60, 96, 30, 5),
    `<rect x="20" y="28" width="80" height="58" rx="10" fill="${C.latte}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="24" y1="45" x2="96" y2="45" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<line x1="24" y1="67" x2="96" y2="67" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="38" cy="45" r="7.5" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="55" cy="45" r="7.5" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="78" cy="45" r="7.5" fill="${C.caramel}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="38" cy="67" r="7.5" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="62" cy="67" r="7.5" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="80" cy="67" r="7.5" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    heart(60, 22, 6, C.rose, 2.2),
  ].join(''),

  unit_c6: () => [
    halo(C.sageSoft),
    `<circle cx="84" cy="34" r="14" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M12 90Q60 72 108 90V96H12Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<rect x="37" y="60" width="12" height="28" rx="4" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="43" cy="50" r="18" fill="${C.sage}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="32" cy="55" r="11" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.5"/>`,
    `<line x1="80" y1="88" x2="80" y2="70" stroke="${C.sage}" stroke-width="3"/>`,
    `<circle cx="80" cy="66" r="8" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="80" cy="66" r="3" fill="${C.sun}"/>`,
  ].join(''),

  unit_a1: () => [
    halo(C.terraSoft),
    steam([50, 62, 73], 29, 13, C.caramelDark),
    gShadow(60, 96, 26, 5.5),
    `<path d="M40 34H80L74 91H46Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M46.5 72H73.5L72.5 89H47.5Z" fill="${C.sun}"/>`,
    `<path d="M44 54H76L73.5 72H46.5Z" fill="${C.choco}"/>`,
    `<path d="M42 38H78L76 54H44Z" fill="${C.latteMid}"/>`,
    `<rect x="44" y="39" width="6" height="44" rx="2" fill="${C.cream}" opacity="0.5"/>`,
    `<path d="M67 80L78 24" stroke="${C.cinnamon}" stroke-width="4"/>`,
    `<circle cx="52" cy="46" r="1.8" fill="${C.cinnamon}"/>`,
    `<circle cx="62" cy="44" r="1.8" fill="${C.cinnamon}"/>`,
    `<circle cx="58" cy="50" r="1.6" fill="${C.cinnamon}"/>`,
  ].join(''),

  unit_a2: () => [
    halo(C.cobaltSoft),
    gShadow(60, 95, 28, 5),
    bubble(18, 28, 50, 34, 34, 72, C.cobaltSoft, C.ink, 2.8),
    `<line x1="28" y1="40" x2="58" y2="40" stroke="${C.cobalt}" stroke-width="3.5"/>`,
    `<line x1="28" y1="50" x2="48" y2="50" stroke="${C.cobaltLight}" stroke-width="3.5"/>`,
    bubble(52, 46, 50, 34, 86, 90, C.roseSoft, C.ink, 2.8),
    `<line x1="62" y1="58" x2="90" y2="58" stroke="${C.rose}" stroke-width="3.5"/>`,
    `<line x1="62" y1="68" x2="82" y2="68" stroke="${C.roseLight}" stroke-width="3.5"/>`,
    heart(60, 22, 5.5, C.cinnamon, 2),
  ].join(''),

  unit_a3: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 28, 5),
    `<circle cx="60" cy="58" r="32" fill="${C.cream}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<circle cx="60" cy="58" r="14" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M51 28L54 45M69 28L66 45" stroke="${C.cinnamon}" stroke-width="7"/>`,
    `<path d="M51 88L54 71M69 88L66 71" stroke="${C.cinnamon}" stroke-width="7"/>`,
    `<path d="M30 49L47 52M30 67L47 64" stroke="${C.cinnamon}" stroke-width="7"/>`,
    `<path d="M90 49L73 52M90 67L73 64" stroke="${C.cinnamon}" stroke-width="7"/>`,
    `<circle cx="60" cy="58" r="32" fill="none" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="58" r="14" fill="none" stroke="${C.ink}" stroke-width="2.8"/>`,
  ].join(''),

  unit_a4: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 32, 5.5),
    `<rect x="18" y="34" width="44" height="54" rx="8" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M29 34C29 22 51 22 51 34" fill="none" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="76" cy="50" r="22" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="76" y1="50" x2="76" y2="38" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<line x1="76" y1="50" x2="86" y2="54" stroke="${C.cinnamon}" stroke-width="2.8"/>`,
    `<circle cx="76" cy="50" r="2.6" fill="${C.ink}"/>`,
    `<circle cx="72" cy="84" r="12" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<text x="72" y="89" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="13" fill="${C.ink}">€</text>`,
  ].join(''),

  unit_a5: () => [
    halo(C.cobaltSoft),
    gShadow(60, 97, 30, 5),
    `<path d="M48 34V26Q48 22 53 22H67Q72 22 72 26V34" fill="none" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<rect x="24" y="34" width="72" height="54" rx="12" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="40" y="34" width="7" height="54" fill="${C.caramel}" stroke="${C.ink}" stroke-width="2"/>`,
    `<rect x="73" y="34" width="7" height="54" fill="${C.caramel}" stroke="${C.ink}" stroke-width="2"/>`,
    `<rect x="52" y="54" width="16" height="14" rx="3" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M56 61L60 57L64 61" fill="none" stroke="${C.cobalt}" stroke-width="2.2"/>`,
    `<circle cx="34" cy="91" r="4" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2"/>`,
    `<circle cx="86" cy="91" r="4" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  unit_a6: () => [
    halo(C.plumSoft),
    gShadow(60, 96, 32, 5),
    `<rect x="26" y="49" width="12" height="7" rx="2.5" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="82" y="49" width="12" height="7" rx="2.5" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="20" y="54" width="38" height="32" rx="8" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="62" y="54" width="38" height="32" rx="8" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="47" y="21" width="11" height="7" rx="2.5" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="62" y="21" width="11" height="7" rx="2.5" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="41" y="26" width="38" height="32" rx="8" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.8"/>`,
    spark(26, 34, 5.5, C.sun),
    spark(95, 34, 5, C.sun),
    `<circle cx="60" cy="42" r="5.5" fill="${C.cream}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  // === Dialogue Scenes (6) ===
  scene_cafe: () => [
    `<rect x="10" y="14" width="100" height="92" rx="20" fill="${C.caramelSoft}" stroke="${C.latteDark}" stroke-width="2.4"/>`,
    `<path d="M10 34H110L104 46H16Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M24 34L22 46M42 34L41 46M60 34V46M78 34L79 46M96 34L98 46" stroke="${C.cream}" stroke-width="4.5"/>`,
    `<rect x="18" y="72" width="84" height="28" rx="6" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="14" y="68" width="92" height="8" rx="4" fill="${C.latteDark}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<rect x="26" y="48" width="24" height="20" rx="4" fill="${C.silver}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="33" y="57" width="10" height="11" fill="${C.espresso}"/>`,
    `<rect x="64" y="52" width="18" height="16" rx="4" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M82 55Q89 56 87 63H82" fill="none" stroke="${C.ink}" stroke-width="2.2"/>`,
    steam([70, 76], 49, 9, C.caramelDark),
    `<ellipse cx="94" cy="64" rx="8" ry="3.5" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  scene_meet_friend: () => [
    `<rect x="10" y="14" width="100" height="92" rx="20" fill="${C.cobaltSoft}" stroke="${C.cobaltLight}" stroke-width="2.4"/>`,
    `<circle cx="90" cy="30" r="10" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="10" y="80" width="100" height="26" rx="0" fill="${C.latteMid}"/>`,
    `<rect x="28" y="66" width="64" height="12" rx="4" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<line x1="36" y1="78" x2="36" y2="92" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="84" y1="78" x2="84" y2="92" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="42" cy="48" r="10" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M30 78C30 62 54 62 54 78Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="78" cy="48" r="10" fill="${C.skin2}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M66 78C66 62 90 62 90 78Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.4"/>`,
    bubble(45, 22, 26, 16, 52, 42, C.cream, C.ink, 2),
    heart(58, 30, 3.8, C.cinnamon, 0),
  ].join(''),

  scene_help_street: () => [
    `<rect x="10" y="14" width="100" height="92" rx="20" fill="${C.terraSoft}" stroke="${C.terraLight}" stroke-width="2.4"/>`,
    `<rect x="16" y="42" width="32" height="44" rx="4" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M13 42L32 28L51 42Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="26" y="54" width="12" height="14" rx="2" fill="${C.cobaltSoft}" stroke="${C.ink}" stroke-width="2"/>`,
    `<rect x="10" y="84" width="100" height="22" fill="${C.latteMid}"/>`,
    `<line x1="74" y1="30" x2="74" y2="90" stroke="${C.espresso}" stroke-width="4"/>`,
    `<path d="M58 34H90L98 41L90 48H58Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<line x1="66" y1="41" x2="86" y2="41" stroke="${C.cream}" stroke-width="2.6"/>`,
    `<rect x="60" y="64" width="28" height="22" rx="4" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M69 64V86M79 64V86" stroke="${C.cream}" stroke-width="2"/>`,
  ].join(''),

  scene_hello_park: () => [
    `<rect x="10" y="14" width="100" height="92" rx="20" fill="${C.sageSoft}" stroke="${C.sageLight}" stroke-width="2.4"/>`,
    `<circle cx="28" cy="30" r="10" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M10 74Q60 62 110 74V106H10Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M46 106Q60 80 74 106Z" fill="${C.latte}"/>`,
    `<rect x="78" y="54" width="9" height="22" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<circle cx="82" cy="44" r="16" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="42" cy="58" r="8" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M32 82C32 69 52 69 52 82Z" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M51 70L59 58" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="24" cy="86" r="4" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="1.6"/>`,
    `<circle cx="94" cy="88" r="4" fill="${C.sun}" stroke="${C.ink}" stroke-width="1.6"/>`,
  ].join(''),

  scene_zoo: () => [
    `<rect x="10" y="14" width="100" height="92" rx="20" fill="${C.caramelSoft}" stroke="${C.caramel}" stroke-width="2.4"/>`,
    `<path d="M22 86V42Q60 18 98 42V86" fill="none" stroke="${C.choco}" stroke-width="7"/>`,
    `<path d="M22 86V42Q60 18 98 42V86" fill="none" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M10 82H110V106H10Z" fill="${C.sageLight}"/>`,
    `<circle cx="44" cy="60" r="15" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="44" cy="62" r="10" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
    eyeDot(40, 60, 1.8), eyeDot(48, 60, 1.8),
    `<rect x="74" y="42" width="9" height="32" rx="4" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<ellipse cx="78" cy="40" rx="8" ry="6" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="18" y="72" width="84" height="10" rx="3" fill="${C.latteDark}" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  scene_snack_table: () => [
    `<rect x="10" y="14" width="100" height="92" rx="20" fill="${C.roseSoft}" stroke="${C.roseLight}" stroke-width="2.4"/>`,
    `<rect x="16" y="62" width="88" height="36" rx="8" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="16" y="62" width="22" height="36" fill="${C.terraLight}" opacity="0.55"/>`,
    `<rect x="60" y="62" width="22" height="36" fill="${C.terraLight}" opacity="0.55"/>`,
    `<circle cx="34" cy="54" r="11" fill="${C.red}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M34 43L37 37" stroke="${C.choco}" stroke-width="2.4"/>`,
    `<rect x="54" y="40" width="16" height="24" rx="4" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="56" y="42" width="12" height="5" fill="${C.cream}" opacity="0.6"/>`,
    `<path d="M78 62L88 46L98 62Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="88" cy="55" r="2.2" fill="${C.caramelDark}"/>`,
  ].join(''),

  // === Unit C1: Hello & Feelings (10) ===
  hola: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 26, 5),
    `<path d="M36 68V40Q36 35 41 35Q45 35 45 40V52L46 28Q46 23 51 23Q56 23 56 28V48L59 25Q60 20 65 21Q69 22 68 27L65 50L72 34Q74 29 79 31Q82 33 80 38L72 58L82 52Q87 50 89 55Q90 59 86 63L69 81Q56 92 42 84Q36 78 36 68Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M24 38Q19 46 23 55M92 30Q98 38 96 47" fill="none" stroke="${C.cinnamon}" stroke-width="3"/>`,
    spark(26, 26, 5, C.sun),
    spark(92, 22, 4, C.terracotta),
  ].join(''),

  adios: () => [
    halo(C.cobaltSoft),
    gShadow(60, 96, 26, 5),
    `<rect x="20" y="24" width="38" height="68" rx="6" fill="${C.latte}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M24 26L46 34V86L24 90Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="40" cy="60" r="2.8" fill="${C.sun}"/>`,
    `<path d="M68 68V44Q68 40 72 40Q76 40 76 44V54L79 34Q80 30 84 31Q88 32 87 36L83 56L91 44Q94 41 97 44Q98 47 95 51L82 72Q74 82 66 76Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M62 28H75M67 22H78" stroke="${C.cobalt}" stroke-width="2.8"/>`,
  ].join(''),

  buenos_dias: () => [
    halo(C.caramelSoft),
    `<path d="M60 22V31M32 34L39 40M88 34L81 40M22 60H32M98 60H88" stroke="${C.caramelDark}" stroke-width="3.6"/>`,
    `<circle cx="60" cy="64" r="23" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    eyeDot(52, 60, 2.6), eyeDot(68, 60, 2.6),
    `<path d="M54 67Q60 73 66 67" fill="none" stroke="${C.ink}" stroke-width="2.5"/>`,
    `<path d="M14 82Q38 66 64 80Q86 68 106 82V94Q60 106 14 94Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M14 88Q60 75 106 88" fill="none" stroke="${C.sage}" stroke-width="2.6"/>`,
  ].join(''),

  buenas_noches: () => [
    halo(C.cobalt, 48, 46, 60, 62),
    `<path d="M68 24A27 27 0 1 0 88 70A21 21 0 1 1 68 24Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    spark(84, 34, 6, C.cream),
    spark(32, 36, 4.5, C.cream),
    spark(72, 82, 4, C.sun),
    `<rect x="28" y="68" width="28" height="26" rx="3" fill="${C.latte}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M24 70L42 56L60 70Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<rect x="37" y="76" width="10" height="10" rx="2" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  por_favor: () => [
    halo(C.roseSoft),
    gShadow(60, 96, 26, 5),
    spark(60, 23, 5.5, C.sun),
    `<path d="M58 84L44 74Q38 69 40 60L47 36Q49 30 55 32Q58 34 58 40V84Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M62 84L76 74Q82 69 80 60L73 36Q71 30 65 32Q62 34 62 40V84Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M44 63Q50 56 56 62M76 63Q70 56 64 62" fill="none" stroke="${C.inkSoft}" stroke-width="2" opacity="0.65"/>`,
    `<rect x="42" y="80" width="36" height="14" rx="6" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M31 44Q25 50 28 58M89 44Q95 50 92 58" fill="none" stroke="${C.caramel}" stroke-width="2.6"/>`,
  ].join(''),

  gracias: () => [
    halo(C.terraSoft),
    gShadow(60, 97, 26, 5),
    heart(60, 44, 15, C.rose, 3),
    `<path d="M49 39Q51 34 55 34" fill="none" stroke="${C.cream}" stroke-width="2.6"/>`,
    `<path d="M26 70Q34 56 46 66L58 76H42Q28 79 26 70Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M94 70Q86 56 74 66L62 76H78Q92 79 94 70Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="36" y="75" width="48" height="14" rx="7" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="2.6"/>`,
    spark(32, 34, 4.5, C.sun),
    spark(88, 34, 4.5, C.sun),
  ].join(''),

  si: () => [
    halo(C.sageSoft),
    gShadow(60, 96, 28, 5),
    `<circle cx="60" cy="58" r="34" fill="${C.sage}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M43 59L55 71L79 44" fill="none" stroke="${C.cream}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>`,
    spark(26, 30, 5, C.sun),
    spark(95, 28, 4.5, C.sun),
  ].join(''),

  no: () => [
    halo(C.latte),
    gShadow(60, 96, 26, 5),
    `<circle cx="60" cy="58" r="32" fill="${C.roseSoft}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M44 68V42Q44 37 48 37Q52 37 52 42V50V36Q52 31 56 31Q60 31 60 36V50V35Q60 30 64 30Q68 30 68 35V50V40Q68 35 72 35Q76 35 76 40V66Q76 78 60 78Q44 78 44 68Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<line x1="36" y1="80" x2="84" y2="36" stroke="${C.rose}" stroke-width="5" opacity="0.78"/>`,
  ].join(''),

  estoy_feliz: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 26, 5),
    `<path d="M22 44Q36 58 42 62M98 44Q84 58 78 62" fill="none" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<circle cx="60" cy="58" r="28" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M45 53Q50 47 55 53M65 53Q70 47 75 53" fill="none" stroke="${C.ink}" stroke-width="3"/>`,
    `<ellipse cx="43" cy="61" rx="5" ry="3" fill="${C.cheek}" opacity="0.8"/>`,
    `<ellipse cx="77" cy="61" rx="5" ry="3" fill="${C.cheek}" opacity="0.8"/>`,
    `<path d="M46 64Q60 79 74 64Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.6"/>`,
    spark(26, 26, 5.5, C.terracotta),
    spark(94, 26, 5, C.cobaltLight),
  ].join(''),

  tengo_sueno: () => [
    halo(C.plumSoft),
    gShadow(60, 97, 26, 5),
    `<rect x="24" y="64" width="72" height="24" rx="12" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="56" cy="58" r="24" fill="${C.skin1}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M43 56Q48 61 53 56M61 56Q66 61 71 56" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<ellipse cx="57" cy="68" rx="5" ry="4.5" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M36 46Q40 24 72 28L76 46Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="77" cy="28" r="5" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<text x="86" y="42" font-family="Andika, sans-serif" font-weight="700" font-size="14" fill="${C.plum}">z</text>`,
    `<text x="95" y="29" font-family="Andika, sans-serif" font-weight="700" font-size="17" fill="${C.cobalt}">Z</text>`,
  ].join(''),

  // === Unit C2: Colours & Rainbow (10) ===
  color_rojo: () => paintSplash(C.red, '#F08C85', `<circle cx="74" cy="70" r="8" fill="${C.cream}" opacity="0.28"/>`),
  color_azul: () => paintSplash(C.blue, C.cobaltLight, `<path d="M42 70Q52 62 62 70T80 70" fill="none" stroke="${C.cream}" stroke-width="3.2" opacity="0.8"/>`),
  color_amarillo: () => paintSplash(C.yellow, '#FFF4BA', spark(60, 62, 10, C.cream)),
  color_verde: () => paintSplash(C.green, '#88C89C', leaf(62, 62, 12, 6.5, -28, C.cream)),
  color_naranja: () => paintSplash(C.orange, '#F7B580', `<circle cx="62" cy="62" r="10" fill="none" stroke="${C.cream}" stroke-width="2.6"/><path d="M62 52V72M52 62H72" stroke="${C.cream}" stroke-width="2"/>`),
  color_morado: () => paintSplash(C.purple, C.plumLight, `<g fill="${C.cream}" opacity="0.8"><circle cx="56" cy="58" r="4.5"/><circle cx="65" cy="58" r="4.5"/><circle cx="60.5" cy="66" r="4.5"/></g>`),
  color_rosa: () => paintSplash(C.pink, '#F8CED8', heart(60, 62, 8.5, C.cream, 0)),
  color_marron: () => paintSplash(C.choco, '#B4825C', `<ellipse cx="62" cy="62" rx="10" ry="7" transform="rotate(-25 62 62)" fill="none" stroke="${C.cream}" stroke-width="2.5"/><path d="M55 66Q62 60 69 58" fill="none" stroke="${C.cream}" stroke-width="2"/>`),
  color_blanco: () => paintSplash(C.cream, '#FFFFFF', `<circle cx="60" cy="62" r="14" fill="none" stroke="${C.cobaltLight}" stroke-width="2.6" stroke-dasharray="4 4"/>`),
  color_negro: () => paintSplash(C.black, '#7B6F68', `<path d="M66 52A11 11 0 1 0 66 72A8 8 0 1 1 66 52Z" fill="${C.cream}" opacity="0.85"/>`),

  // === Unit C3: Animals at the Zoo (10) ===
  perro: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 28, 5.5),
    `<path d="M26 42Q16 54 24 72Q32 76 36 58Z" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M94 42Q104 54 96 72Q88 76 84 58Z" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="56" r="28" fill="${C.caramel}" stroke="${C.ink}" stroke-width="3"/>`,
    `<ellipse cx="60" cy="66" rx="14" ry="11" fill="${C.latte}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M40 77Q60 89 80 77L78 88Q60 96 42 88Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="60" cy="87" r="4.5" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
    eyeDot(48, 50, 3.2), eyeDot(72, 50, 3.2),
    `<ellipse cx="60" cy="61" rx="6" ry="4.5" fill="${C.ink}"/>`,
    `<path d="M55 69Q60 76 65 69" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  gato: () => [
    halo(C.terraSoft),
    gShadow(60, 97, 28, 5),
    `<path d="M36 44L29 22L50 34Z" fill="${C.orange}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M84 44L91 22L70 34Z" fill="${C.orange}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M36 39L33 27L45 34Z" fill="${C.roseLight}"/>`,
    `<path d="M84 39L87 27L75 34Z" fill="${C.roseLight}"/>`,
    `<ellipse cx="60" cy="58" rx="30" ry="25" fill="${C.orange}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M54 34V43M60 33V44M66 34V43" stroke="${C.choco}" stroke-width="3"/>`,
    eyeDot(48, 54, 3.2), eyeDot(72, 54, 3.2),
    `<path d="M56 62H64L60 67Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="1.8"/>`,
    `<path d="M53 70Q57 74 60 69Q63 74 67 70" fill="none" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M22 60L38 62M22 68L38 67M98 60L82 62M98 68L82 67" stroke="${C.ink}" stroke-width="2.1"/>`,
    `<path d="M86 82Q100 84 96 72" fill="none" stroke="${C.orange}" stroke-width="6"/>`,
    `<path d="M86 82Q100 84 96 72" fill="none" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  leon: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 30, 5),
    `<path d="M60 16L68 25L80 21L83 33L95 36L92 48L101 58L92 68L95 80L83 83L80 94L68 90L60 98L52 90L40 94L37 83L25 80L28 68L19 58L28 48L25 36L37 33L40 21L52 25Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="44" cy="39" r="7" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="76" cy="39" r="7" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="60" cy="58" r="24" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    eyeDot(50, 53, 2.8), eyeDot(70, 53, 2.8),
    `<path d="M55 61H65L60 67Z" fill="${C.ink}"/>`,
    `<path d="M52 70Q56 75 60 69Q64 75 68 70" fill="none" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  oso: () => [
    halo(C.latte),
    gShadow(60, 97, 28, 5),
    `<circle cx="34" cy="33" r="11" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="34" cy="33" r="5.5" fill="${C.latteDark}"/>`,
    `<circle cx="86" cy="33" r="11" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="86" cy="33" r="5.5" fill="${C.latteDark}"/>`,
    `<ellipse cx="60" cy="60" rx="33" ry="29" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<ellipse cx="60" cy="67" rx="15" ry="12" fill="${C.latte}" stroke="${C.ink}" stroke-width="2.4"/>`,
    eyeDot(47, 52, 3), eyeDot(73, 52, 3),
    `<ellipse cx="60" cy="62" rx="6" ry="4.5" fill="${C.ink}"/>`,
    `<path d="M54 71Q60 76 66 71" fill="none" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  pajaro: () => [
    halo(C.cobaltSoft),
    `<path d="M18 82L102 74" stroke="${C.choco}" stroke-width="5.5"/>`,
    `<path d="M18 82L102 74" stroke="${C.ink}" stroke-width="1.6"/>`,
    leaf(92, 68, 8, 4.5, -25, C.sageLight),
    `<path d="M36 58L20 48L28 66Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M48 34Q53 20 62 28Q66 19 72 30" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<ellipse cx="60" cy="54" rx="26" ry="21" fill="${C.blue}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M44 62Q62 76 79 62Q71 74 52 72Z" fill="${C.cream}"/>`,
    `<path d="M47 52Q60 46 68 58Q57 65 45 58Z" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M84 48L98 53L84 59Z" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.5"/>`,
    eyeDot(74, 46, 3),
    `<line x1="54" y1="74" x2="54" y2="80" stroke="${C.orange}" stroke-width="3"/>`,
    `<line x1="66" y1="73" x2="66" y2="79" stroke="${C.orange}" stroke-width="3"/>`,
  ].join(''),

  pez: () => [
    halo(C.cobaltSoft),
    `<circle cx="94" cy="36" r="4.5" fill="${C.cream}" stroke="${C.cobalt}" stroke-width="2"/>`,
    `<circle cx="88" cy="24" r="3" fill="${C.cream}" stroke="${C.cobalt}" stroke-width="2"/>`,
    `<path d="M22 60L38 44V76Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M48 40Q60 22 76 42Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<ellipse cx="62" cy="60" rx="30" ry="20" fill="${C.orange}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M52 44Q46 60 52 76M64 41Q58 60 64 79" fill="none" stroke="${C.cream}" stroke-width="3.2" opacity="0.8"/>`,
    `<path d="M48 64Q58 58 62 70" fill="${C.yellow}" stroke="${C.ink}" stroke-width="2.2"/>`,
    eyeDot(78, 56, 3),
    `<path d="M86 64Q89 67 91 64" fill="none" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  rana: () => [
    halo(C.sageSoft),
    `<ellipse cx="60" cy="86" rx="40" ry="12" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M60 86L96 80" stroke="${C.sageSoft}" stroke-width="4"/>`,
    `<circle cx="42" cy="40" r="11" fill="${C.green}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="78" cy="40" r="11" fill="${C.green}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="42" cy="40" r="6" fill="${C.cream}" stroke="${C.ink}" stroke-width="2"/>`,
    `<circle cx="78" cy="40" r="6" fill="${C.cream}" stroke="${C.ink}" stroke-width="2"/>`,
    eyeDot(42, 40, 2.8), eyeDot(78, 40, 2.8),
    `<ellipse cx="60" cy="66" rx="30" ry="20" fill="${C.green}" stroke="${C.ink}" stroke-width="3"/>`,
    `<ellipse cx="60" cy="74" rx="18" ry="10" fill="${C.cream}" opacity="0.65"/>`,
    `<ellipse cx="38" cy="60" rx="5" ry="3" fill="${C.cheek}" opacity="0.7"/>`,
    `<ellipse cx="82" cy="60" rx="5" ry="3" fill="${C.cheek}" opacity="0.7"/>`,
    `<path d="M44 62Q60 72 76 62" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
  ].join(''),

  mono: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 26, 5),
    `<circle cx="28" cy="54" r="10" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="28" cy="54" r="5" fill="${C.skin2}"/>`,
    `<circle cx="92" cy="54" r="10" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="92" cy="54" r="5" fill="${C.skin2}"/>`,
    `<path d="M84 82Q106 86 100 66Q96 58 92 64" fill="none" stroke="${C.choco}" stroke-width="6"/>`,
    `<path d="M84 82Q106 86 100 66" fill="none" stroke="${C.ink}" stroke-width="2"/>`,
    `<circle cx="60" cy="56" r="27" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M60 40C47 36 40 46 42 56C36 62 40 78 60 78C80 78 84 62 78 56C80 46 73 36 60 40Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.4"/>`,
    eyeDot(51, 53, 2.8), eyeDot(69, 53, 2.8),
    `<circle cx="57" cy="62" r="1.4" fill="${C.ink}"/><circle cx="63" cy="62" r="1.4" fill="${C.ink}"/>`,
    `<path d="M48 67Q60 76 72 67" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
  ].join(''),

  delfin: () => [
    halo(C.ice),
    `<path d="M22 68C28 32 72 22 92 50L104 54L89 60C80 54 66 56 54 70L40 80L36 72L22 76Z" fill="${C.blue}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M56 33L52 20L68 32" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.5"/>`,
    `<path d="M32 68C44 50 72 44 88 55" fill="none" stroke="${C.cream}" stroke-width="4" opacity="0.65"/>`,
    eyeDot(83, 49, 2.4),
    `<path d="M12 82Q28 70 44 82T76 82T108 82V94Q60 102 12 94Z" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="24" cy="40" r="3.5" fill="${C.cream}" stroke="${C.cobalt}" stroke-width="1.8"/>`,
  ].join(''),

  pinguino: () => [
    halo(C.ice),
    gShadow(60, 96, 26, 5),
    `<ellipse cx="46" cy="91" rx="10" ry="5" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<ellipse cx="74" cy="91" rx="10" ry="5" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<ellipse cx="32" cy="64" rx="8" ry="18" transform="rotate(20 32 64)" fill="${C.black}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<ellipse cx="88" cy="64" rx="8" ry="18" transform="rotate(-20 88 64)" fill="${C.black}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<ellipse cx="60" cy="58" rx="28" ry="34" fill="${C.black}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M40 50C40 40 52 38 60 44C68 38 80 40 80 50C82 70 76 88 60 88C44 88 38 70 40 50Z" fill="${C.cream}"/>`,
    eyeDot(50, 46, 2.8), eyeDot(70, 46, 2.8),
    `<path d="M53 53H67L60 63Z" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.3"/>`,
  ].join(''),

  // === Unit C4: Yummy Fruit & Snacks (10) ===
  manzana: () => [
    halo(C.roseSoft),
    gShadow(60, 96, 26, 5),
    `<path d="M60 36Q60 22 67 19" fill="none" stroke="${C.choco}" stroke-width="4.5"/>`,
    leaf(74, 27, 12, 5.5, -24, C.green),
    `<path d="M60 39C48 26 24 38 28 65C31 86 48 96 60 88C72 96 89 86 92 65C96 38 72 26 60 39Z" fill="${C.red}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M40 48Q36 60 40 70" fill="none" stroke="${C.cream}" stroke-width="4" opacity="0.65"/>`,
    `<circle cx="43" cy="43" r="2.5" fill="${C.cream}" opacity="0.7"/>`,
  ].join(''),

  platano: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 28, 5),
    `<path d="M84 26Q98 54 78 78Q54 98 22 86Q20 79 26 76Q54 81 70 62Q82 44 76 28Z" fill="${C.yellow}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M77 28L79 21L84 22L83 28Z" fill="${C.choco}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M22 86L18 82L22 77" fill="${C.choco}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M72 44Q64 68 38 78" fill="none" stroke="${C.cream}" stroke-width="3.4" opacity="0.7"/>`,
  ].join(''),

  pina: () => [
    halo(C.caramelSoft),
    gShadow(60, 98, 24, 5),
    `<path d="M60 14L50 38L60 32L70 38Z" fill="${C.green}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M42 20L52 40L38 36Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M78 20L68 40L82 36Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<ellipse cx="60" cy="66" rx="25" ry="29" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M42 50L78 82M42 82L78 50M38 66L60 40L82 66L60 92Z" fill="none" stroke="${C.caramelDark}" stroke-width="2.2"/>`,
  ].join(''),

  fresa: () => [
    halo(C.roseSoft),
    gShadow(60, 97, 22, 4.5),
    `<path d="M60 28C32 24 24 54 40 76Q60 98 80 76C96 54 88 24 60 28Z" fill="${C.red}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M60 28L40 24L49 38L60 29L71 38L80 24Z" fill="${C.green}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M60 24V17" stroke="${C.choco}" stroke-width="3"/>`,
    `<g fill="${C.sun}"><circle cx="46" cy="48" r="2.2"/><circle cx="60" cy="46" r="2.2"/><circle cx="74" cy="48" r="2.2"/><circle cx="52" cy="62" r="2.2"/><circle cx="68" cy="62" r="2.2"/><circle cx="60" cy="76" r="2.2"/></g>`,
  ].join(''),

  pan: () => [
    halo(C.caramelSoft),
    gShadow(60, 94, 34, 5.5),
    `<rect x="18" y="42" width="84" height="40" rx="20" fill="${C.caramel}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M26 56Q60 48 94 56" fill="none" stroke="${C.sun}" stroke-width="4.5" opacity="0.6"/>`,
    `<path d="M36 44L44 64M56 43L64 63M76 44L84 64" stroke="${C.choco}" stroke-width="3.2"/>`,
  ].join(''),

  leche: () => [
    halo(C.cobaltSoft),
    gShadow(60, 97, 28, 5),
    `<path d="M40 24H58L62 42V88Q62 92 58 92H40Q36 92 36 88V42Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="38" y="18" width="22" height="8" rx="3" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="37" y="54" width="24" height="16" fill="${C.cobaltLight}"/>`,
    `<path d="M72 52H96L92 90Q84 94 76 90Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<ellipse cx="84" cy="52" rx="12" ry="4" fill="${C.latte}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M76 58L78 82" stroke="${C.cobaltSoft}" stroke-width="3"/>`,
  ].join(''),

  agua: () => [
    halo(C.ice),
    gShadow(60, 97, 24, 5),
    `<path d="M36 28H84L76 90Q60 95 44 90Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M39 48Q50 42 60 48T81 48L75 88Q60 92 45 88Z" fill="${C.cobaltLight}"/>`,
    `<path d="M44 58Q54 53 64 58T76 58" fill="none" stroke="${C.cream}" stroke-width="2.6" opacity="0.75"/>`,
    `<path d="M48 34L51 82" stroke="${C.cream}" stroke-width="3" opacity="0.5"/>`,
    `<path d="M60 16Q68 27 68 33A8 8 0 0 1 52 33Q52 27 60 16Z" fill="${C.blue}" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  queso: () => [
    halo(C.caramelSoft),
    gShadow(60, 94, 34, 5.5),
    `<path d="M18 58L80 28L102 48V78L18 86Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M18 58L102 48V78L18 86Z" fill="${C.yellow}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M18 58L80 28L102 48Z" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="42" cy="68" r="6" fill="${C.caramel}"/>`,
    `<circle cx="68" cy="70" r="8" fill="${C.caramel}"/>`,
    `<circle cx="86" cy="59" r="4.5" fill="${C.caramel}"/>`,
    `<circle cx="62" cy="43" r="4" fill="${C.caramelDark}" opacity="0.5"/>`,
  ].join(''),

  helado: () => [
    halo(C.roseSoft),
    gShadow(60, 98, 18, 4.5),
    `<path d="M40 58L60 96L80 58Z" fill="${C.caramel}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="48" y1="62" x2="66" y2="84" stroke="${C.choco}" stroke-width="1.8"/>`,
    `<line x1="72" y1="62" x2="54" y2="84" stroke="${C.choco}" stroke-width="1.8"/>`,
    `<circle cx="60" cy="50" r="20" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="31" r="14" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="17" r="5" fill="${C.red}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  me_gusta_el_helado: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 28, 5),
    `<circle cx="44" cy="58" r="22" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    eyeDot(38, 54, 2.4), eyeDot(50, 54, 2.4),
    `<path d="M36 63Q44 71 52 63" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M74 62L86 90L98 62Z" fill="${C.caramel}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="86" cy="54" r="13" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="86" cy="40" r="8" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.4"/>`,
    heart(68, 28, 8.5, C.rose, 2.4),
  ].join(''),

  // === Unit C5: Exact Countables (1..10) & Family (6) ===
  count_1: () => drawCount(1),
  count_2: () => drawCount(2),
  count_3: () => drawCount(3),
  count_4: () => drawCount(4),
  count_5: () => drawCount(5),
  count_6: () => drawCount(6),
  count_7: () => drawCount(7),
  count_8: () => drawCount(8),
  count_9: () => drawCount(9),
  count_10: () => drawCount(10),

  mama: () => halo(C.roseSoft) + personBust({
    skin: C.skin1, shirt: C.rose, hair: C.espresso,
    hairBack: `<path d="M32 48Q30 74 42 74H78Q90 74 88 48Z" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2.8"/>`,
    hairFront: `<path d="M38 44Q42 26 60 25Q78 26 82 44Q72 34 60 36Q48 34 38 44Z" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2.6"/>`,
  }),

  papa: () => halo(C.cobaltSoft) + personBust({
    skin: C.skin2, shirt: C.cobalt, hair: C.espresso, moustache: true,
    hairFront: `<path d="M39 42Q40 24 60 24Q80 24 81 42Q72 32 60 32Q48 32 39 42Z" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2.6"/>`,
  }),

  hermano: () => halo(C.sageSoft) + personBust({
    skin: C.skin1, shirt: C.sage, hair: C.choco, collar: C.sun,
    hairFront: `<path d="M39 43Q42 22 60 26Q64 20 72 28Q81 26 81 43Q72 34 60 35Q48 34 39 43Z" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.6"/>`,
  }),

  hermana: () => halo(C.caramelSoft) + personBust({
    skin: C.skin1, shirt: C.terracotta, hair: C.choco, collar: C.cream,
    hairBack: `<circle cx="34" cy="40" r="10" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.6"/><circle cx="86" cy="40" r="10" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.6"/><circle cx="40" cy="34" r="4" fill="${C.sun}" stroke="${C.ink}" stroke-width="1.8"/><circle cx="80" cy="34" r="4" fill="${C.sun}" stroke="${C.ink}" stroke-width="1.8"/>`,
    hairFront: `<path d="M39 44Q44 26 60 26Q76 26 81 44Q71 35 60 36Q49 35 39 44Z" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.6"/>`,
  }),

  abuela: () => halo(C.plumSoft) + personBust({
    skin: C.skin1, shirt: C.plum, hair: C.silver, glasses: true, collar: C.roseSoft,
    hairBack: `<circle cx="60" cy="21" r="11" fill="${C.silver}" stroke="${C.ink}" stroke-width="2.6"/>`,
    hairFront: `<path d="M38 45Q42 26 60 26Q78 26 82 45Q72 36 60 37Q48 36 38 45Z" fill="${C.silver}" stroke="${C.ink}" stroke-width="2.6"/>`,
  }),

  abuelo: () => halo(C.latte) + personBust({
    skin: C.skin2, shirt: C.choco, hair: C.silver, glasses: true, moustache: true, collar: C.caramelSoft,
    hairFront: `<path d="M38 44Q36 34 45 34V46Z" fill="${C.silver}" stroke="${C.ink}" stroke-width="2"/><path d="M82 44Q84 34 75 34V46Z" fill="${C.silver}" stroke="${C.ink}" stroke-width="2"/>`,
    cap: `<path d="M36 36Q42 20 74 22Q90 24 88 36Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.6"/><line x1="36" y1="36" x2="88" y2="36" stroke="${C.ink}" stroke-width="2.8"/>`,
  }),

  // === Unit C6: Body, Nature & Move (10) ===
  mano: () => [
    halo(C.terraSoft),
    gShadow(60, 97, 22, 4.5),
    `<path d="M40 72L28 56Q24 51 29 48Q33 46 37 51L44 60V31Q44 26 49 26Q53 26 53 31V50V24Q53 19 58 19Q63 19 63 24V50V26Q63 21 68 21Q72 21 72 26V52V36Q72 31 77 31Q81 31 81 36V66Q81 86 60 88Q44 88 40 72Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M49 66Q60 62 71 67" fill="none" stroke="${C.inkSoft}" stroke-width="2" opacity="0.6"/>`,
  ].join(''),

  pie: () => [
    halo(C.cobaltSoft),
    gShadow(60, 95, 30, 5),
    `<path d="M38 24H58L56 58Q60 66 76 66Q92 66 94 78Q94 88 72 88H44Q30 88 30 72Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="90" cy="69" r="5" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<circle cx="80" cy="64" r="4" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="34" y="20" width="28" height="10" rx="4" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  ojo: () => [
    halo(C.cobaltSoft),
    `<path d="M36 42L28 32M52 36L50 24M68 36L70 24M84 42L92 32" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M14 62Q60 22 106 62Q60 100 14 62Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<circle cx="60" cy="62" r="20" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="60" cy="62" r="10" fill="${C.ink}"/>`,
    `<circle cx="54" cy="55" r="4.5" fill="${C.cream}"/>`,
  ].join(''),

  boca: () => [
    halo(C.roseSoft),
    `<path d="M22 52Q42 40 60 47Q78 40 98 52Q78 88 60 88Q42 88 22 52Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M32 56Q60 79 88 56Q60 63 32 56Z" fill="${C.espresso}"/>`,
    `<path d="M36 56Q60 64 84 56L80 51Q60 56 40 51Z" fill="${C.cream}"/>`,
    `<path d="M46 72Q60 62 74 72Q60 82 46 72Z" fill="${C.roseLight}"/>`,
  ].join(''),

  sol: () => [
    halo(C.caramelSoft),
    `<g stroke="${C.caramelDark}" stroke-width="4.5"><line x1="60" y1="14" x2="60" y2="25"/><line x1="60" y1="95" x2="60" y2="106"/><line x1="14" y1="60" x2="25" y2="60"/><line x1="95" y1="60" x2="106" y2="60"/><line x1="27" y1="27" x2="35" y2="35"/><line x1="85" y1="85" x2="93" y2="93"/><line x1="93" y1="27" x2="85" y2="35"/><line x1="35" y1="85" x2="27" y2="93"/></g>`,
    `<circle cx="60" cy="60" r="27" fill="${C.sun}" stroke="${C.ink}" stroke-width="3.2"/>`,
    eyeDot(50, 56, 2.8), eyeDot(70, 56, 2.8),
    `<ellipse cx="44" cy="64" rx="4.5" ry="2.6" fill="${C.cheek}" opacity="0.7"/>`,
    `<ellipse cx="76" cy="64" rx="4.5" ry="2.6" fill="${C.cheek}" opacity="0.7"/>`,
    `<path d="M51 66Q60 74 69 66" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
  ].join(''),

  luna: () => [
    halo(C.cobalt, 48, 46, 60, 62),
    `<path d="M70 24A32 32 0 1 0 92 78A25 25 0 1 1 70 24Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="3.2"/>`,
    spark(84, 34, 6.5, C.cream),
    spark(92, 54, 4.5, C.sun),
    spark(72, 22, 4, C.cream),
  ].join(''),

  estrella: () => [
    halo(C.cobaltSoft),
    `<path d="M60 16L72 44L102 47L79 67L86 96L60 80L34 96L41 67L18 47L48 44Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M60 28L67 47L86 49L71 62L75 79L60 70Z" fill="${C.cream}" opacity="0.28"/>`,
    spark(22, 26, 4.5, C.terracotta),
    spark(96, 24, 4, C.cobalt),
  ].join(''),

  arbol: () => [
    halo(C.sageSoft),
    gShadow(60, 96, 24, 5),
    `<rect x="51" y="64" width="18" height="30" rx="5" fill="${C.choco}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="40" r="22" fill="${C.green}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="40" cy="54" r="16" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="80" cy="54" r="16" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="60" cy="50" r="18" fill="${C.green}"/>`,
    `<circle cx="52" cy="40" r="4" fill="${C.red}" stroke="${C.ink}" stroke-width="1.6"/>`,
    `<circle cx="72" cy="52" r="4" fill="${C.red}" stroke="${C.ink}" stroke-width="1.6"/>`,
  ].join(''),

  flor: () => [
    halo(C.caramelSoft),
    gShadow(60, 98, 18, 4),
    `<line x1="60" y1="54" x2="60" y2="94" stroke="${C.sage}" stroke-width="5"/>`,
    leaf(44, 78, 13, 6, -32, C.sageLight),
    leaf(76, 74, 13, 6, 30, C.sageLight),
    `<circle cx="60" cy="26" r="13" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="82" cy="42" r="13" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="74" cy="64" r="12" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="46" cy="64" r="12" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="38" cy="42" r="13" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="60" cy="46" r="12" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.8"/>`,
  ].join(''),

  vamos: () => [
    halo(C.sageSoft),
    gShadow(62, 95, 30, 5),
    `<path d="M18 56H34M12 68H32M20 80H36" stroke="${C.cinnamon}" stroke-width="3.2"/>`,
    `<path d="M36 46L50 40L58 58L88 64Q98 66 96 79H34Q30 70 36 46Z" fill="${C.sage}" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="32" y="76" width="66" height="10" rx="5" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M58 58L66 52M64 62L72 56" stroke="${C.cream}" stroke-width="2.6"/>`,
    `<path d="M78 26H98L91 19M98 26L91 33" fill="none" stroke="${C.cobalt}" stroke-width="3.6"/>`,
  ].join(''),

  // === Unit A1: Café & Spanish Latte (10) ===
  cafe_con_leche: () => [
    halo(C.caramelSoft),
    steam([48, 60], 39, 14, C.caramelDark),
    gShadow(58, 95, 34, 6),
    cupBase({ cx: 56, cy: 66, w: 50, h: 36, fill: C.cream, rim: C.cinnamon, latteHeart: true }),
    `<path d="M84 85L100 81" stroke="${C.silver}" stroke-width="4"/>`,
    `<ellipse cx="102" cy="80" rx="5" ry="3" fill="${C.silver}" stroke="${C.ink}" stroke-width="1.8"/>`,
  ].join(''),

  leche_condensada: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 32, 5.5),
    `<rect x="20" y="30" width="38" height="46" rx="6" transform="rotate(-18 39 53)" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<ellipse cx="34" cy="30" rx="19" ry="6" transform="rotate(-18 34 30)" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M52 38Q72 42 74 68" fill="none" stroke="${C.cream}" stroke-width="8"/>`,
    `<path d="M52 38Q72 42 74 68" fill="none" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M56 64H92L87 92Q74 96 61 92Z" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M59 80H89L87 91Q74 95 61 91Z" fill="${C.sun}"/>`,
  ].join(''),

  con_hielo: () => [
    halo(C.ice),
    gShadow(60, 96, 24, 5),
    `<path d="M68 20L60 80" stroke="${C.cinnamon}" stroke-width="4.5"/>`,
    `<path d="M36 32H84L76 92Q60 96 44 92Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M40 50H80L75 90Q60 94 45 90Z" fill="${C.caramel}"/>`,
    `<rect x="44" y="42" width="14" height="14" rx="3" transform="rotate(-12 51 49)" fill="${C.ice}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="62" y="48" width="14" height="14" rx="3" transform="rotate(15 69 55)" fill="${C.ice}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="52" y="64" width="13" height="13" rx="3" transform="rotate(8 58 70)" fill="${C.ice}" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  caliente: () => [
    halo(C.terraSoft),
    steam([44, 58, 72], 42, 22, C.cinnamon),
    gShadow(58, 95, 28, 5.5),
    cupBase({ cx: 56, cy: 68, w: 46, h: 36, fill: C.terracotta, rim: C.espresso, latteHeart: false }),
    `<circle cx="48" cy="30" r="2.2" fill="${C.orange}"/>`,
    `<circle cx="67" cy="24" r="2.6" fill="${C.cinnamon}"/>`,
  ].join(''),

  sin_azucar: () => [
    halo(C.cobaltSoft),
    gShadow(60, 95, 26, 5),
    `<rect x="36" y="42" width="32" height="32" rx="6" transform="rotate(-8 52 58)" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="56" y="54" width="24" height="24" rx="5" transform="rotate(10 68 66)" fill="${C.latte}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="60" cy="58" r="36" fill="none" stroke="${C.cobalt}" stroke-width="6" opacity="0.88"/>`,
    `<line x1="34" y1="84" x2="86" y2="32" stroke="${C.cobalt}" stroke-width="6" opacity="0.88"/>`,
  ].join(''),

  canela: () => [
    halo(C.terraSoft),
    gShadow(60, 96, 28, 5),
    `<rect x="28" y="40" width="66" height="16" rx="8" transform="rotate(-24 60 48)" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="32" cy="60" r="7" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="26" y="56" width="68" height="16" rx="8" transform="rotate(16 60 64)" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="88" cy="72" r="7" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M56 38L64 76" stroke="${C.latte}" stroke-width="5"/>`,
    `<path d="M56 38L64 76" stroke="${C.ink}" stroke-width="1.8"/>`,
    spark(84, 30, 5, C.caramel),
    spark(32, 30, 4, C.cinnamon),
  ].join(''),

  para_llevar: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 24, 5),
    `<path d="M38 36H82L74 92H46Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M40 52H80L77 74H43Z" fill="${C.latteDark}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="60" cy="63" r="6" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M34 36L40 24H80L86 36Z" fill="${C.espresso}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="30" y1="36" x2="90" y2="36" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M88 54H103L97 48M103 54L97 60" fill="none" stroke="${C.sage}" stroke-width="3"/>`,
  ].join(''),

  para_tomar_aqui: () => [
    halo(C.sageSoft),
    gShadow(60, 97, 36, 5),
    `<ellipse cx="60" cy="78" rx="38" ry="10" fill="${C.latteDark}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<line x1="60" y1="88" x2="60" y2="96" stroke="${C.ink}" stroke-width="4.5"/>`,
    cupBase({ cx: 58, cy: 58, w: 38, h: 28, fill: C.cream, rim: C.sage, latteHeart: true }),
    steam([52, 64], 38, 10, C.caramelDark),
  ].join(''),

  cuanto_cuesta: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 26, 5),
    `<path d="M60 16Q52 24 48 34" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M26 48L50 28L94 60L70 86L26 54Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="48" cy="40" r="4.5" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<text x="64" y="69" text-anchor="middle" transform="rotate(36 64 62)" font-family="Andika, sans-serif" font-weight="700" font-size="25" fill="${C.cinnamon}">€</text>`,
    `<circle cx="30" cy="82" r="10" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.5"/>`,
  ].join(''),

  la_cuenta: () => [
    halo(C.latte),
    gShadow(60, 96, 36, 5),
    `<path d="M36 22H80V82L73 76L66 82L58 76L50 82L43 76L36 82Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<line x1="45" y1="36" x2="71" y2="36" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="45" y1="48" x2="66" y2="48" stroke="${C.inkSoft}" stroke-width="2.4"/>`,
    `<line x1="45" y1="58" x2="70" y2="58" stroke="${C.inkSoft}" stroke-width="2.4"/>`,
    `<text x="58" y="72" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="13" fill="${C.cinnamon}">€€</text>`,
    `<ellipse cx="60" cy="88" rx="40" ry="7.5" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="2.8"/>`,
  ].join(''),

  // === Unit A2: Greetings & Small Talk (10) ===
  hola_como_estas: () => [
    halo(C.cobaltSoft),
    bubble(18, 22, 54, 38, 36, 70, C.cream, C.ink, 3),
    `<text x="45" y="49" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="25" fill="${C.cobalt}">?</text>`,
    `<path d="M62 84V58Q62 54 66 54Q70 54 70 58V66L73 46Q74 42 78 43Q82 44 81 48L78 66L86 55Q89 52 92 55Q93 58 90 62L78 82Q70 92 62 84Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    spark(92, 34, 5, C.sun),
  ].join(''),

  muy_bien_gracias: () => [
    halo(C.sageSoft),
    gShadow(60, 96, 26, 5),
    `<circle cx="52" cy="56" r="24" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    eyeDot(44, 52, 2.6), eyeDot(60, 52, 2.6),
    `<path d="M43 60Q52 70 61 60" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M78 76V56Q78 52 82 52L85 38Q86 33 91 35Q94 37 92 43L90 52H96Q101 52 100 58L97 74Q95 79 88 79H78Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.6"/>`,
    spark(26, 30, 5, C.sage),
  ].join(''),

  mucho_gusto: () => [
    halo(C.roseSoft),
    gShadow(60, 95, 32, 5),
    `<path d="M16 54L36 44L56 58L44 74L16 64Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M104 54L84 44L64 58L76 74L104 64Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<ellipse cx="60" cy="62" rx="22" ry="13" fill="${C.skin1}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M48 63Q54 70 60 63Q66 70 72 63" fill="none" stroke="${C.ink}" stroke-width="2.4"/>`,
    heart(60, 30, 8, C.cinnamon, 2.2),
  ].join(''),

  me_llamo: () => [
    halo(C.caramelSoft),
    gShadow(60, 95, 34, 5),
    `<rect x="18" y="34" width="84" height="54" rx="10" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M18 44Q18 34 28 34H92Q102 34 102 44V52H18Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="38" cy="68" r="8" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M27 84Q38 74 49 84" fill="${C.cobalt}"/>`,
    `<line x1="56" y1="66" x2="90" y2="66" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<line x1="56" y1="77" x2="80" y2="77" stroke="${C.latteDark}" stroke-width="2.8"/>`,
    `<circle cx="60" cy="24" r="5" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  de_donde_eres: () => [
    halo(C.cobaltSoft),
    gShadow(60, 97, 26, 5),
    `<circle cx="56" cy="62" r="30" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M40 46Q52 44 54 56Q48 64 38 66L32 58Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M62 56Q76 52 78 68Q68 78 60 72Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M78 24Q92 24 92 38Q92 50 78 62Q64 50 64 38Q64 24 78 24Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="78" cy="38" r="5.5" fill="${C.cream}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  hasta_manana: () => [
    halo(C.caramelSoft),
    `<path d="M16 74H104" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M22 74A18 18 0 0 1 54 74Z" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M66 74A18 18 0 0 1 98 74Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M38 46Q60 18 82 42" fill="none" stroke="${C.cobalt}" stroke-width="3.2" stroke-dasharray="5 5"/>`,
    `<path d="M76 42L84 44L82 35" fill="none" stroke="${C.cobalt}" stroke-width="3"/>`,
    `<circle cx="38" cy="34" r="7" fill="${C.cream}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  hasta_luego: () => [
    halo(C.cobaltSoft),
    gShadow(60, 96, 26, 5),
    `<circle cx="48" cy="58" r="24" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="48" y1="58" x2="48" y2="42" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<line x1="48" y1="58" x2="60" y2="62" stroke="${C.cinnamon}" stroke-width="2.8"/>`,
    `<path d="M76 68V44Q76 40 80 40Q84 40 84 44V54L87 35Q88 31 92 32Q96 33 95 37L91 56L98 46Q101 43 103 46Q104 49 101 53L88 74Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.6"/>`,
  ].join(''),

  disculpa: () => [
    halo(C.plumSoft),
    gShadow(60, 96, 26, 5),
    bubble(20, 26, 48, 32, 38, 67, C.cream, C.ink, 2.8),
    `<path d="M35 42H53" stroke="${C.plum}" stroke-width="3.2"/>`,
    `<circle cx="44" cy="36" r="2.2" fill="${C.plum}"/>`,
    `<path d="M62 84V56Q62 51 66 51Q70 51 70 56V62V45Q70 40 74 40Q78 40 78 45V62V48Q78 43 82 43Q86 43 86 48V74Q86 88 74 88Q62 88 62 84Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M92 38Q98 46 95 55M82 26Q94 28 97 38" fill="none" stroke="${C.plum}" stroke-width="2.8"/>`,
    spark(26, 80, 4.5, C.sun),
  ].join(''),

  perdon: () => [
    halo(C.roseSoft),
    gShadow(60, 96, 26, 5),
    `<circle cx="60" cy="58" r="30" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M44 50Q49 46 54 50M66 50Q71 46 76 50" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M48 68Q60 60 72 68" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="32" cy="36" r="10" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.4"/>`,
    heart(32, 36, 4.5, C.cream, 0),
  ].join(''),

  que_buen_dia: () => [
    halo(C.cobaltSoft),
    `<circle cx="48" cy="40" r="18" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M48 16V12M24 40H19M30 22L26 18M66 22L70 18" stroke="${C.caramelDark}" stroke-width="3.2"/>`,
    `<path d="M48 68Q48 56 60 56Q68 48 80 56Q92 56 92 68Q92 76 80 76H56Q48 76 48 68Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<line x1="34" y1="94" x2="34" y2="78" stroke="${C.sage}" stroke-width="3"/>`,
    `<circle cx="34" cy="76" r="7" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<circle cx="34" cy="76" r="2.6" fill="${C.sun}"/>`,
  ].join(''),

  // === Unit A3: Everyday Survival Chunks (10) ===
  no_entiendo: () => [
    halo(C.plumSoft),
    gShadow(60, 97, 24, 5),
    `<circle cx="54" cy="62" r="24" fill="${C.skin1}" stroke="${C.ink}" stroke-width="3"/>`,
    eyeDot(46, 58, 2.6), eyeDot(62, 58, 2.6),
    `<path d="M44 50L50 52M58 52L64 49" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M47 71Q54 67 61 71" fill="none" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M78 24Q94 24 94 35Q94 42 84 44V49" fill="none" stroke="${C.cinnamon}" stroke-width="4.5"/>`,
    `<circle cx="84" cy="56" r="2.8" fill="${C.cinnamon}"/>`,
  ].join(''),

  mas_despacio: () => [
    halo(C.sageSoft),
    gShadow(60, 92, 34, 5),
    `<path d="M22 76C22 46 68 42 74 76Z" fill="${C.sage}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="48" cy="62" r="10" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<circle cx="84" cy="64" r="12" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.8"/>`,
    eyeDot(88, 61, 2.4),
    `<path d="M84 70Q88 73 91 69" fill="none" stroke="${C.ink}" stroke-width="2"/>`,
    `<rect x="26" y="75" width="12" height="10" rx="4" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="60" y="75" width="12" height="10" rx="4" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M22 36Q34 26 46 36T70 36" fill="none" stroke="${C.cobalt}" stroke-width="3"/>`,
  ].join(''),

  puede_repetir: () => [
    halo(C.cobaltSoft),
    `<path d="M36 44A28 28 0 0 1 86 46" fill="none" stroke="${C.cobalt}" stroke-width="6"/>`,
    `<path d="M77 45L88 50L89 37" fill="none" stroke="${C.cobalt}" stroke-width="5"/>`,
    `<path d="M84 74A28 28 0 0 1 34 72" fill="none" stroke="${C.cinnamon}" stroke-width="6"/>`,
    `<path d="M43 73L32 68L31 81" fill="none" stroke="${C.cinnamon}" stroke-width="5"/>`,
    `<circle cx="60" cy="59" r="9" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.6"/>`,
  ].join(''),

  como_se_dice: () => [
    halo(C.caramelSoft),
    bubble(18, 30, 46, 32, 32, 72, C.cobaltSoft, C.ink, 2.8),
    `<text x="41" y="53" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="22" fill="${C.cobalt}">?</text>`,
    bubble(56, 48, 46, 32, 86, 90, C.cream, C.ink, 2.8),
    `<circle cx="79" cy="64" r="9" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.2"/>`,
    spark(82, 28, 5, C.cinnamon),
  ].join(''),

  donde_esta_el_bano: () => [
    halo(C.cobaltSoft),
    gShadow(60, 96, 32, 5),
    `<rect x="18" y="26" width="84" height="62" rx="12" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<line x1="60" y1="36" x2="60" y2="78" stroke="${C.cream}" stroke-width="2.6"/>`,
    `<circle cx="39" cy="44" r="6" fill="${C.cream}"/>`,
    `<rect x="33" y="52" width="12" height="24" rx="4" fill="${C.cream}"/>`,
    `<circle cx="81" cy="44" r="6" fill="${C.cream}"/>`,
    `<path d="M72 74L81 51L90 74Z" fill="${C.cream}"/>`,
  ].join(''),

  necesito_ayuda: () => [
    halo(C.terraSoft),
    `<circle cx="60" cy="58" r="28" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M51 32L54 45M69 32L66 45M34 50L47 53M34 66L47 63M86 50L73 53M86 66L73 63M51 84L54 71M69 84L66 71" stroke="${C.cinnamon}" stroke-width="5.5"/>`,
    `<circle cx="60" cy="58" r="12" fill="${C.cobaltSoft}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M18 32L44 48" stroke="${C.skin1}" stroke-width="8"/>`,
    `<path d="M18 32L44 48" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  un_momento: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 24, 5),
    `<rect x="34" y="20" width="52" height="8" rx="4" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="34" y="88" width="52" height="8" rx="4" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M40 28H80C80 46 66 54 60 58C66 62 80 70 80 88H40C40 70 54 62 60 58C54 54 40 46 40 28Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M47 42H73Q60 54 47 42Z" fill="${C.sun}"/>`,
    `<path d="M44 86Q60 66 76 86Z" fill="${C.caramel}"/>`,
    `<line x1="60" y1="56" x2="60" y2="76" stroke="${C.caramelDark}" stroke-width="2.2" stroke-dasharray="3 3"/>`,
  ].join(''),

  esta_bien: () => [
    halo(C.sageSoft),
    gShadow(60, 96, 26, 5),
    `<rect x="26" y="26" width="68" height="64" rx="18" fill="${C.sage}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M42 60L54 72L78 44" fill="none" stroke="${C.cream}" stroke-width="7.5" stroke-linecap="round"/>`,
  ].join(''),

  lo_siento: () => [
    halo(C.plumSoft),
    gShadow(60, 95, 26, 5),
    `<path d="M30 62Q24 44 42 40Q52 24 72 34Q90 36 88 54Q96 66 80 70H38Q24 70 30 62Z" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M46 78L42 86M62 78L58 86M76 78L72 86" stroke="${C.cobalt}" stroke-width="3.2"/>`,
    heart(60, 52, 9, C.rose, 2.2),
  ].join(''),

  claro_que_si: () => [
    halo(C.caramelSoft),
    `<g stroke="${C.sun}" stroke-width="5"><line x1="60" y1="14" x2="60" y2="24"/><line x1="60" y1="92" x2="60" y2="102"/><line x1="16" y1="58" x2="26" y2="58"/><line x1="94" y1="58" x2="104" y2="58"/><line x1="28" y1="26" x2="35" y2="33"/><line x1="92" y1="26" x2="85" y2="33"/></g>`,
    `<circle cx="60" cy="58" r="28" fill="${C.sage}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M46 59L56 69L75 46" fill="none" stroke="${C.cream}" stroke-width="7" stroke-linecap="round"/>`,
  ].join(''),

  // === Unit A4: Numbers, Time & Shopping (10) ===
  veinte: () => [
    halo(C.cobaltSoft),
    gShadow(60, 96, 30, 5),
    `<rect x="18" y="30" width="84" height="56" rx="14" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<rect x="26" y="38" width="68" height="40" rx="8" fill="${C.cream}" stroke="${C.ink}" stroke-width="2"/>`,
    `<text x="60" y="69" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="34" fill="${C.cobalt}">20</text>`,
    `<circle cx="96" cy="28" r="9" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  cincuenta: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 30, 5),
    `<ellipse cx="60" cy="78" rx="34" ry="12" fill="${C.caramelDark}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<ellipse cx="60" cy="68" rx="34" ry="12" fill="${C.caramel}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="60" cy="54" r="30" fill="${C.sun}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<circle cx="60" cy="54" r="23" fill="none" stroke="${C.caramelDark}" stroke-width="2" stroke-dasharray="4 3"/>`,
    `<text x="60" y="64" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="27" fill="${C.ink}">50</text>`,
  ].join(''),

  cien: () => [
    halo(C.sageSoft),
    gShadow(60, 95, 34, 5),
    `<rect x="14" y="34" width="92" height="52" rx="10" fill="${C.sage}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<rect x="22" y="42" width="76" height="36" rx="6" fill="${C.cream}" stroke="${C.ink}" stroke-width="2"/>`,
    `<text x="60" y="69" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="28" fill="${C.sage}">100</text>`,
    spark(60, 22, 6, C.sun),
  ].join(''),

  a_que_hora_abre: () => [
    halo(C.terraSoft),
    gShadow(60, 97, 30, 5),
    `<path d="M60 18L40 38M60 18L80 38" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="60" cy="18" r="3.5" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
    `<rect x="22" y="38" width="76" height="46" rx="10" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="48" cy="61" r="16" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<line x1="48" y1="61" x2="48" y2="51" stroke="${C.ink}" stroke-width="2.5"/>`,
    `<line x1="48" y1="61" x2="57" y2="61" stroke="${C.cinnamon}" stroke-width="2.5"/>`,
    `<line x1="72" y1="53" x2="88" y2="53" stroke="${C.sage}" stroke-width="4"/>`,
    `<line x1="72" y1="65" x2="84" y2="65" stroke="${C.sageLight}" stroke-width="4"/>`,
  ].join(''),

  hoy: () => [
    halo(C.terraSoft),
    gShadow(60, 97, 28, 5),
    `<rect x="24" y="26" width="72" height="64" rx="12" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M24 38Q24 26 36 26H84Q96 26 96 38V44H24Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<rect x="38" y="18" width="7" height="16" rx="3.5" fill="${C.silver}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="75" y="18" width="7" height="16" rx="3.5" fill="${C.silver}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<circle cx="60" cy="67" r="14" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.8"/>`,
    heart(60, 67.5, 5.5, C.cinnamon, 0),
  ].join(''),

  manana: () => [
    halo(C.caramelSoft),
    gShadow(60, 97, 28, 5),
    `<rect x="22" y="30" width="60" height="58" rx="10" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M22 40Q22 30 32 30H72Q82 30 82 40V46H22Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<rect x="34" y="22" width="6" height="14" rx="3" fill="${C.silver}" stroke="${C.ink}" stroke-width="2"/>`,
    `<rect x="64" y="22" width="6" height="14" rx="3" fill="${C.silver}" stroke="${C.ink}" stroke-width="2"/>`,
    `<circle cx="52" cy="68" r="11" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M62 24Q88 24 94 48" fill="none" stroke="${C.cinnamon}" stroke-width="3.6"/>`,
    `<path d="M87 44L95 51L99 41" fill="none" stroke="${C.cinnamon}" stroke-width="3.2"/>`,
  ].join(''),

  aceptan_tarjeta: () => [
    halo(C.cobaltSoft),
    gShadow(60, 95, 32, 5),
    `<rect x="16" y="38" width="76" height="48" rx="10" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="16" y="48" width="76" height="9" fill="${C.espresso}"/>`,
    `<rect x="26" y="64" width="16" height="12" rx="3" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M96 42Q106 54 96 66M102 36Q114 54 102 72" fill="none" stroke="${C.cinnamon}" stroke-width="3"/>`,
  ].join(''),

  en_efectivo: () => [
    halo(C.sageSoft),
    gShadow(60, 96, 32, 5),
    `<rect x="16" y="34" width="72" height="42" rx="8" transform="rotate(-8 52 55)" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="50" cy="54" r="11" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<text x="50" y="59" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="13" fill="${C.sage}">€</text>`,
    `<circle cx="76" cy="78" r="14" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="90" cy="68" r="11" fill="${C.caramel}" stroke="${C.ink}" stroke-width="2.6"/>`,
  ].join(''),

  tiene_mas_grande: () => [
    halo(C.terraSoft),
    gShadow(60, 96, 36, 5),
    `<path d="M18 65L27 56Q35 61 43 56L52 65L46 72L42 69V86H28V69L24 72Z" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M52 40L64 29Q75 36 86 29L98 40L91 50L86 46V86H64V46L59 50Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M35 49V31M29 37L35 30L41 37" fill="none" stroke="${C.sage}" stroke-width="3.2"/>`,
  ].join(''),

  quisiera_comprar_esto: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 30, 5),
    `<path d="M34 52L46 28M86 52L74 28" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M20 52H100L90 88H30Z" fill="${C.caramel}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="25" y1="64" x2="95" y2="64" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<line x1="28" y1="76" x2="92" y2="76" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<rect x="44" y="34" width="28" height="18" rx="4" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<line x1="58" y1="34" x2="58" y2="52" stroke="${C.cream}" stroke-width="4"/>`,
  ].join(''),

  // === Unit A5: Getting Around & Travel (10) ===
  estacion: () => [
    halo(C.cobaltSoft),
    gShadow(60, 96, 36, 5),
    `<rect x="20" y="36" width="80" height="54" rx="8" fill="${C.latte}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M16 38L60 16L104 38Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="34" r="9" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<line x1="60" y1="34" x2="60" y2="28" stroke="${C.ink}" stroke-width="2"/>`,
    `<line x1="60" y1="34" x2="65" y2="34" stroke="${C.cinnamon}" stroke-width="2"/>`,
    `<rect x="34" y="54" width="52" height="36" rx="16" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="44" y="61" width="32" height="14" rx="4" fill="${C.ice}" stroke="${C.ink}" stroke-width="2"/>`,
    `<circle cx="45" cy="83" r="3" fill="${C.sun}"/><circle cx="75" cy="83" r="3" fill="${C.sun}"/>`,
  ].join(''),

  aeropuerto: () => [
    halo(C.ice),
    `<path d="M18 82Q20 72 34 74Q42 66 52 74Q60 76 56 86H20Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M22 66L92 38Q102 34 102 41Q100 46 88 52L30 76Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M52 54L36 32L48 30L68 48Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<path d="M22 66L16 52L24 50L34 62Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="78" cy="48" r="2.2" fill="${C.cobalt}"/>`,
    `<circle cx="68" cy="52" r="2.2" fill="${C.cobalt}"/>`,
  ].join(''),

  autobus: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 36, 5),
    `<rect x="16" y="34" width="88" height="48" rx="12" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="24" y="42" width="22" height="18" rx="4" fill="${C.ice}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="52" y="42" width="22" height="18" rx="4" fill="${C.ice}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<rect x="80" y="42" width="18" height="18" rx="4" fill="${C.ice}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<line x1="16" y1="68" x2="104" y2="68" stroke="${C.sun}" stroke-width="4.5"/>`,
    `<circle cx="34" cy="84" r="10" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="34" cy="84" r="4" fill="${C.silver}"/>`,
    `<circle cx="86" cy="84" r="10" fill="${C.espresso}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="86" cy="84" r="4" fill="${C.silver}"/>`,
  ].join(''),

  mapa: () => [
    halo(C.sageSoft),
    gShadow(60, 96, 34, 5),
    `<path d="M18 36L44 26L76 38L102 28V82L76 92L44 80L18 90Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M18 36L44 26V80L18 90Z" fill="${C.sageSoft}"/>`,
    `<path d="M76 38L102 28V82L76 92Z" fill="${C.caramelSoft}"/>`,
    `<path d="M24 68Q48 56 64 62T96 52" fill="none" stroke="${C.cobalt}" stroke-width="3.6"/>`,
    `<line x1="44" y1="26" x2="44" y2="80" stroke="${C.ink}" stroke-width="2"/>`,
    `<line x1="76" y1="38" x2="76" y2="92" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M60 30Q70 30 70 40Q70 48 60 56Q50 48 50 40Q50 30 60 30Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="60" cy="40" r="3.5" fill="${C.cream}"/>`,
  ].join(''),

  a_la_derecha: () => [
    halo(C.cobaltSoft),
    gShadow(60, 97, 16, 4),
    `<line x1="56" y1="54" x2="56" y2="94" stroke="${C.choco}" stroke-width="7"/>`,
    `<path d="M26 30H78L98 46L78 62H26Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M40 46H78M68 38L79 46L68 54" fill="none" stroke="${C.cream}" stroke-width="4.5"/>`,
  ].join(''),

  a_la_izquierda: () => [
    halo(C.cobaltSoft),
    gShadow(60, 97, 16, 4),
    `<line x1="64" y1="54" x2="64" y2="94" stroke="${C.choco}" stroke-width="7"/>`,
    `<path d="M94 30H42L22 46L42 62H94Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M80 46H42M52 38L41 46L52 54" fill="none" stroke="${C.cream}" stroke-width="4.5"/>`,
  ].join(''),

  todo_recto: () => [
    halo(C.sageSoft),
    gShadow(60, 97, 18, 4),
    `<path d="M26 92L46 58H74L94 92Z" fill="${C.latteDark}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<line x1="60" y1="64" x2="60" y2="88" stroke="${C.cream}" stroke-width="3" stroke-dasharray="5 5"/>`,
    `<path d="M60 18L84 42H68V70H52V42H36Z" fill="${C.sage}" stroke="${C.ink}" stroke-width="3"/>`,
  ].join(''),

  esta_cerca: () => [
    halo(C.sageSoft),
    `<path d="M36 74Q60 88 84 74" fill="none" stroke="${C.ink}" stroke-width="3" stroke-dasharray="4 5"/>`,
    `<path d="M36 30Q49 30 49 43Q49 54 36 68Q23 54 23 43Q23 30 36 30Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="36" cy="43" r="4.5" fill="${C.cream}"/>`,
    `<path d="M84 30Q97 30 97 43Q97 54 84 68Q71 54 71 43Q71 30 84 30Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<circle cx="84" cy="43" r="4.5" fill="${C.cream}"/>`,
  ].join(''),

  reserva: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 28, 5),
    `<rect x="24" y="24" width="60" height="68" rx="10" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="40" y="18" width="28" height="12" rx="4" fill="${C.choco}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<line x1="36" y1="44" x2="72" y2="44" stroke="${C.inkSoft}" stroke-width="2.8"/>`,
    `<line x1="36" y1="56" x2="64" y2="56" stroke="${C.inkSoft}" stroke-width="2.8"/>`,
    `<circle cx="48" cy="74" r="9" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M44 74L47 77L53 71" fill="none" stroke="${C.cream}" stroke-width="2.4"/>`,
    `<circle cx="84" cy="48" r="10" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<circle cx="84" cy="48" r="3.5" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="1.8"/>`,
    `<path d="M84 58V86H92M84 78H91" fill="none" stroke="${C.sun}" stroke-width="6"/>`,
    `<path d="M84 58V86H92M84 78H91" fill="none" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  medico: () => [
    halo(C.roseSoft),
    gShadow(60, 96, 30, 5),
    `<path d="M46 36V26Q46 22 52 22H68Q74 22 74 26V36" fill="none" stroke="${C.ink}" stroke-width="3"/>`,
    `<rect x="20" y="36" width="80" height="52" rx="12" fill="${C.cream}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M53 48H67V56H75V70H67V78H53V70H45V56H53Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.4"/>`,
  ].join(''),

  // === Unit A6: Instant Patterns & Cognates (10) ===
  verb_quiero: () => [
    halo(C.terraSoft),
    heart(60, 40, 15, C.cinnamon, 3),
    `<path d="M22 66Q34 56 44 68L54 78H34Q22 78 22 66Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M98 66Q86 56 76 68L66 78H86Q98 78 98 66Z" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M40 78H80V88Q60 94 40 88Z" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="2.6"/>`,
    spark(60, 18, 4.5, C.sun),
  ].join(''),

  verb_tengo: () => [
    halo(C.caramelSoft),
    gShadow(60, 96, 26, 5),
    `<rect x="36" y="36" width="48" height="42" rx="8" fill="${C.caramel}" stroke="${C.ink}" stroke-width="3"/>`,
    `<line x1="60" y1="36" x2="60" y2="78" stroke="${C.cream}" stroke-width="5"/>`,
    `<line x1="36" y1="57" x2="84" y2="57" stroke="${C.cream}" stroke-width="5"/>`,
    `<path d="M26 58Q36 74 44 74" fill="none" stroke="${C.skin1}" stroke-width="9"/>`,
    `<path d="M94 58Q84 74 76 74" fill="none" stroke="${C.skin1}" stroke-width="9"/>`,
    `<path d="M26 58Q36 74 44 74M94 58Q84 74 76 74" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`,
  ].join(''),

  verb_voy_a: () => [
    halo(C.sageSoft),
    `<path d="M24 80Q56 44 88 38" fill="none" stroke="${C.cobalt}" stroke-width="3.4" stroke-dasharray="5 5"/>`,
    `<line x1="88" y1="22" x2="88" y2="52" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M88 22L104 28L88 35Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M20 74L32 68L40 80L56 83Q60 88 54 92H18Z" fill="${C.sage}" stroke="${C.ink}" stroke-width="2.8"/>`,
  ].join(''),

  verb_puedo: () => [
    halo(C.cobaltSoft),
    `<circle cx="42" cy="58" r="18" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="42" cy="58" r="6" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M60 58H96V72H88V64H80V72H72V64H60Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="3"/>`,
    spark(80, 32, 6, C.cinnamon),
    spark(26, 30, 4.5, C.cobalt),
  ].join(''),

  nacion: () => [
    halo(C.cobaltSoft),
    gShadow(60, 97, 26, 5),
    `<circle cx="60" cy="60" r="30" fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M40 44Q54 42 56 54Q50 64 42 66L34 56Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M66 56Q80 54 80 70Q70 80 62 74Z" fill="${C.sageLight}" stroke="${C.ink}" stroke-width="2"/>`,
    `<path d="M24 24Q60 34 96 24" fill="none" stroke="${C.ink}" stroke-width="2.2"/>`,
    `<path d="M32 27L38 38L44 29Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="1.8"/>`,
    `<path d="M54 30L60 41L66 30Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="1.8"/>`,
    `<path d="M76 28L82 38L88 26Z" fill="${C.rose}" stroke="${C.ink}" stroke-width="1.8"/>`,
  ].join(''),

  ciudad: () => [
    halo(C.terraSoft),
    gShadow(60, 96, 38, 5),
    `<rect x="18" y="48" width="24" height="44" fill="${C.latte}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M15 48L30 34L45 48Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<rect x="44" y="28" width="32" height="64" fill="${C.caramelSoft}" stroke="${C.ink}" stroke-width="3"/>`,
    `<path d="M44 28Q60 12 76 28Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<rect x="78" y="44" width="24" height="48" fill="${C.terraSoft}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<path d="M75 44L90 32L105 44Z" fill="${C.terracotta}" stroke="${C.ink}" stroke-width="2.6"/>`,
    `<g fill="${C.cobaltLight}" stroke="${C.ink}" stroke-width="1.6"><rect x="52" y="40" width="6" height="8"/><rect x="62" y="40" width="6" height="8"/><rect x="52" y="54" width="6" height="8"/><rect x="62" y="54" width="6" height="8"/><rect x="26" y="58" width="7" height="9"/><rect x="86" y="56" width="7" height="9"/></g>`,
  ].join(''),

  musica: () => [
    halo(C.plumSoft),
    `<path d="M18 76Q60 56 102 74" fill="none" stroke="${C.latteDark}" stroke-width="2.6"/>`,
    `<path d="M18 84Q60 64 102 82" fill="none" stroke="${C.latteDark}" stroke-width="2.6"/>`,
    `<path d="M46 66V30L86 22V58" fill="none" stroke="${C.ink}" stroke-width="5.5"/>`,
    `<path d="M46 39L86 31" stroke="${C.cinnamon}" stroke-width="4"/>`,
    `<ellipse cx="38" cy="68" rx="11" ry="8" transform="rotate(-20 38 68)" fill="${C.plum}" stroke="${C.ink}" stroke-width="2.8"/>`,
    `<ellipse cx="78" cy="60" rx="11" ry="8" transform="rotate(-20 78 60)" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.8"/>`,
    spark(26, 30, 5, C.sun),
  ].join(''),

  telefono: () => [
    halo(C.cobaltSoft),
    gShadow(60, 96, 22, 5),
    `<rect x="34" y="18" width="52" height="78" rx="12" fill="${C.espresso}" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<rect x="40" y="28" width="40" height="54" rx="5" fill="${C.cobaltSoft}" stroke="${C.ink}" stroke-width="2"/>`,
    bubble(44, 38, 28, 18, 52, 62, C.cream, C.ink, 2),
    `<circle cx="60" cy="89" r="3.5" fill="${C.cream}"/>`,
    `<path d="M22 40Q15 52 22 64M98 40Q105 52 98 64" fill="none" stroke="${C.cinnamon}" stroke-width="3.2"/>`,
  ].join(''),

  problema: () => [
    halo(C.terraSoft),
    gShadow(60, 95, 28, 5),
    `<path d="M26 62C22 40 48 36 52 54C56 72 78 70 76 52C74 36 92 40 94 58" fill="none" stroke="${C.cinnamon}" stroke-width="5.5"/>`,
    `<path d="M26 62C22 40 48 36 52 54" fill="none" stroke="${C.ink}" stroke-width="1.6"/>`,
    `<circle cx="72" cy="40" r="14" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<text x="72" y="47" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="18" fill="${C.cobalt}">?</text>`,
    `<line x1="82" y1="50" x2="96" y2="66" stroke="${C.choco}" stroke-width="6"/>`,
  ].join(''),

  perfectamente: () => [
    halo(C.caramelSoft),
    `<circle cx="60" cy="58" r="32" fill="${C.cream}" stroke="${C.ink}" stroke-width="3"/>`,
    `<circle cx="60" cy="58" r="22" fill="${C.cobaltSoft}" stroke="${C.cobalt}" stroke-width="2.6"/>`,
    `<circle cx="60" cy="58" r="12" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<circle cx="60" cy="58" r="4.5" fill="${C.cinnamon}"/>`,
    `<line x1="60" y1="58" x2="92" y2="26" stroke="${C.ink}" stroke-width="3.2"/>`,
    `<path d="M84 26L94 24L92 34Z" fill="${C.sage}" stroke="${C.ink}" stroke-width="2"/>`,
  ].join(''),

  // === Shared Phonics & Tricky Sounds Lab (14, Castilian es-ES) ===
  ph_a: () => phBadge('A', C.terraSoft, C.cinnamon,
    `<path d="M78 36Q96 58 78 78Q92 70 94 57Q92 44 78 36Z" fill="${C.cinnamon}" opacity="0.25"/><path d="M78 46Q90 58 78 70" fill="none" stroke="${C.cinnamon}" stroke-width="3"/>`,
    `<ellipse cx="86" cy="58" rx="11" ry="15" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.6"/><ellipse cx="86" cy="60" rx="6.5" ry="9.5" fill="${C.espresso}"/>`),

  ph_e: () => phBadge('E', C.cobaltSoft, C.cobalt,
    `<path d="M74 82Q86 70 98 82" fill="none" stroke="${C.cobalt}" stroke-width="3"/>`,
    `<ellipse cx="86" cy="58" rx="14" ry="8.5" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.6"/><line x1="75" y1="58" x2="97" y2="58" stroke="${C.cream}" stroke-width="3"/>`),

  ph_i: () => phBadge('I', C.sageSoft, C.sage,
    spark(86, 30, 5.5, C.sun),
    `<path d="M73 56Q86 68 99 56Q86 48 73 56Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.6"/><line x1="76" y1="57" x2="96" y2="57" stroke="${C.sage}" stroke-width="2.5"/>`),

  ph_o: () => phBadge('O', C.caramelSoft, C.caramelDark,
    `<circle cx="86" cy="84" r="7" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
    `<circle cx="86" cy="56" r="11.5" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.6"/><circle cx="86" cy="56" r="6" fill="${C.espresso}"/>`),

  ph_u: () => phBadge('U', C.plumSoft, C.plum,
    `<path d="M84 78A9 9 0 1 0 92 92A7 7 0 1 1 84 78Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="2"/>`,
    `<circle cx="86" cy="56" r="8" fill="${C.rose}" stroke="${C.ink}" stroke-width="2.6"/><circle cx="86" cy="56" r="3.4" fill="${C.espresso}"/>`),

  ph_enie: () => phBadge('Ñ', C.terraSoft, C.cinnamon,
    `<path d="M74 36Q82 23 89 36T101 36" fill="none" stroke="${C.cinnamon}" stroke-width="4.2"/><circle cx="86" cy="64" r="11.5" fill="${C.skin1}" stroke="${C.ink}" stroke-width="2.4"/>` + eyeDot(82, 62, 1.8) + eyeDot(90, 62, 1.8) + `<path d="M82 68Q86 72 90 68" fill="none" stroke="${C.ink}" stroke-width="2"/>`),

  ph_ll: () => phBadge('LL', C.cobaltSoft, C.cobalt,
    `<path d="M74 48Q74 34 88 34Q102 34 102 48Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.5"/><path d="M88 48V74Q88 80 82 80" fill="none" stroke="${C.ink}" stroke-width="2.8"/><path d="M76 58L74 64M98 58L96 64" stroke="${C.cobaltLight}" stroke-width="2.8"/>`),

  ph_rr: () => phBadge('RR', C.caramelSoft, C.cinnamon,
    `<path d="M72 44Q77 32 82 44T92 44T102 44" fill="none" stroke="${C.cinnamon}" stroke-width="3.6"/><path d="M72 58Q77 46 82 58T92 58T102 58" fill="none" stroke="${C.caramelDark}" stroke-width="3.6"/><path d="M76 74Q88 88 100 74" fill="none" stroke="${C.ink}" stroke-width="2.6"/>`),

  ph_j: () => phBadge('J', C.roseSoft, C.rose,
    `<path d="M74 44H94Q102 44 98 34" fill="none" stroke="${C.cinnamon}" stroke-width="3.4"/><path d="M74 58H98Q106 58 102 68" fill="none" stroke="${C.rose}" stroke-width="3.4"/><circle cx="88" cy="80" r="8" fill="${C.red}" stroke="${C.ink}" stroke-width="2.2"/>`),

  ph_h: () => [
    halo(C.latte, 48, 46, 60, 62),
    `<rect x="18" y="20" width="52" height="52" rx="16" fill="${C.cream}" stroke="${C.inkSoft}" stroke-width="2.8" stroke-dasharray="6 5"/>`,
    `<text x="44" y="57" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="33" fill="${C.inkSoft}" opacity="0.45">H</text>`,
    `<path d="M78 46Q78 30 92 34Q102 36 98 54L92 70H80Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.4"/>`,
    `<path d="M82 60Q88 64 94 60" fill="none" stroke="${C.inkSoft}" stroke-width="2"/>`,
    `<line x1="86" y1="42" x2="86" y2="54" stroke="${C.cobalt}" stroke-width="3"/>`,
    `<circle cx="86" cy="82" r="8" fill="${C.roseLight}" stroke="${C.ink}" stroke-width="2.2"/>`,
  ].join(''),

  ph_c: () => phBadge('C', C.cobaltSoft, C.ink,
    `<path d="M74 36L96 36Q102 36 102 44L98 50H74Z" fill="${C.cinnamon}" stroke="${C.ink}" stroke-width="2.2"/><text x="88" y="47" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="11" fill="${C.cream}">k</text><path d="M74 62L96 62Q102 62 102 70L98 76H74Z" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2.2"/><text x="88" y="73" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="11" fill="${C.cream}">th</text>`),

  ph_g: () => phBadge('G', C.sageSoft, C.sage,
    `<circle cx="84" cy="36" r="5" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2"/><circle cx="96" cy="36" r="5" fill="${C.cobalt}" stroke="${C.ink}" stroke-width="2"/><text x="90" y="64" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="26" fill="${C.sage}">ü</text><path d="M74 78Q86 88 98 78" fill="none" stroke="${C.sage}" stroke-width="3"/>`),

  ph_qu: () => phBadge('QU', C.caramelSoft, C.caramelDark,
    `<path d="M74 78L94 60L104 72V84Z" fill="${C.sun}" stroke="${C.ink}" stroke-width="2.4"/><circle cx="92" cy="76" r="2.5" fill="${C.caramel}"/><text x="88" y="46" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="15" fill="${C.ink}">= k</text>`),

  ph_z: () => phBadge('Z', C.terraSoft, C.cinnamon,
    `<path d="M76 34Q92 32 96 48Q82 52 76 34Z" fill="${C.cream}" stroke="${C.ink}" stroke-width="2.2"/><path d="M78 36L92 46" stroke="${C.cobalt}" stroke-width="1.8"/><rect x="78" y="60" width="18" height="24" rx="4" fill="${C.orange}" stroke="${C.ink}" stroke-width="2.4"/><rect x="81" y="63" width="12" height="5" fill="${C.cream}" opacity="0.55"/><text x="87" y="57" text-anchor="middle" font-family="Andika, sans-serif" font-weight="700" font-size="10" fill="${C.cinnamon}">th</text>`),
};

const ART_LABELS = Object.freeze({
  logo_latte: 'Spanish Latte cup with heart foam',
  unit_sound: 'Sound waves and musical note',
  unit_c1: 'Smiling sun and waving hand',
  unit_c2: 'Warm rainbow with clouds',
  unit_c3: 'Friendly zoo lion',
  unit_c4: 'Basket of fruit',
  unit_c5: 'Counting abacus and heart',
  unit_c6: 'Tree, sun and flower',
  unit_a1: 'Iced Spanish latte glass',
  unit_a2: 'Two speech bubbles',
  unit_a3: 'Helpful lifebuoy ring',
  unit_a4: 'Shopping bag, clock and coin',
  unit_a5: 'Travel suitcase',
  unit_a6: 'Interlocking pattern blocks',
  scene_cafe: 'Cosy Spanish café counter',
  scene_meet_friend: 'Two friends meeting on a bench',
  scene_help_street: 'Spanish street corner with signpost',
  scene_hello_park: 'Sunny park path with waving friend',
  scene_zoo: 'Zoo entrance gate with lion and giraffe',
  scene_snack_table: 'Snack table with apple, juice and cheese',
  count_1: 'One dot',
  count_2: 'Two dots',
  count_3: 'Three dots',
  count_4: 'Four dots',
  count_5: 'Five dots',
  count_6: 'Six dots',
  count_7: 'Seven dots',
  count_8: 'Eight dots',
  count_9: 'Nine dots',
  count_10: 'Ten dots',
});

function defaultAlt(artId) {
  if (Object.prototype.hasOwnProperty.call(ART_LABELS, artId)) {
    return ART_LABELS[artId];
  }
  return String(artId || 'Spanish Latte illustration').replace(/_/g, ' ');
}

function unknownArtBody() {
  return [
    halo(C.latte),
    cupBase({ cx: 56, cy: 64, w: 42, h: 30, fill: C.cream, rim: C.latteDark, latteHeart: true }),
  ].join('');
}

export function listKnownArtIds() {
  return Object.keys(ART).sort();
}

export async function loadPicturesManifest() {
  failedUrls.clear();
  if (typeof fetch !== 'function') {
    pictureItems = Object.create(null);
    return { loaded: false, count: 0 };
  }
  try {
    const res = await fetch(MANIFEST_URL, { cache: 'no-cache' });
    if (!res || !res.ok) {
      pictureItems = Object.create(null);
      return { loaded: false, count: 0 };
    }
    const data = await res.json();
    const rawItems = data && typeof data === 'object' && data.items && typeof data.items === 'object'
      ? data.items
      : null;
    const next = Object.create(null);
    let count = 0;
    if (rawItems) {
      for (const [artId, entry] of Object.entries(rawItems)) {
        if (!artId || COUNT_IDS.has(artId)) continue;
        if (!entry || typeof entry !== 'object') continue;
        const imageUrl = entry.imageUrl;
        if (!isSafeRelativePictureUrl(imageUrl)) continue;
        next[artId] = imageUrl.trim();
        count += 1;
      }
    }
    pictureItems = next;
    return { loaded: true, count };
  } catch {
    pictureItems = Object.create(null);
    return { loaded: false, count: 0 };
  }
}

export function hasPictureAsset(artId) {
  if (!artId || typeof artId !== 'string' || COUNT_IDS.has(artId)) return false;
  const url = pictureItems[artId];
  if (!url || failedUrls.has(url)) return false;
  return isSafeRelativePictureUrl(url);
}

export function renderArtSvg(artId, opts = {}) {
  const safeId = typeof artId === 'string' && Object.prototype.hasOwnProperty.call(ART, artId)
    ? artId
    : '';
  const body = safeId ? ART[safeId]() : unknownArtBody();
  const className = opts.className ? ` class="${escapeAttr(opts.className)}"` : '';
  const width = opts.width ? ` width="${escapeAttr(opts.width)}"` : '';
  const height = opts.height ? ` height="${escapeAttr(opts.height)}"` : '';
  const decorative = opts.decorative === true;
  const altText = opts.alt !== undefined ? String(opts.alt) : defaultAlt(safeId || artId);
  const a11y = decorative
    ? ' aria-hidden="true" focusable="false"'
    : ` role="img" aria-label="${escapeAttr(altText)}" focusable="false"`;
  const countAttr = COUNT_IDS.has(safeId)
    ? ` data-count="${safeId.slice('count_'.length)}"`
    : '';
  const idAttr = ` data-art-id="${escapeAttr(safeId || String(artId ?? 'unknown'))}"`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"${width}${height}${className}${idAttr}${countAttr}${a11y}><g stroke-linecap="round" stroke-linejoin="round">${body}</g></svg>`;
}

function replaceImgWithSvg(img) {
  if (!img || !img.parentNode || typeof document === 'undefined') return;
  const src = img.getAttribute('src');
  if (src) failedUrls.add(src);
  const artId = img.getAttribute('data-art-id') || '';
  const opts = {
    className: img.getAttribute('data-art-class') || undefined,
    alt: img.getAttribute('data-art-alt') || undefined,
    decorative: img.getAttribute('data-art-decorative') === '1',
    width: img.getAttribute('data-art-width') || undefined,
    height: img.getAttribute('data-art-height') || undefined,
  };
  const tpl = document.createElement('template');
  tpl.innerHTML = renderArtSvg(artId, opts);
  const svg = tpl.content.firstElementChild;
  if (svg) {
    img.replaceWith(svg);
  }
}

function ensureErrorListener() {
  if (errorListenerInstalled || typeof document === 'undefined') return;
  errorListenerInstalled = true;
  document.addEventListener('error', (event) => {
    const target = event && event.target;
    if (!target || target.tagName !== 'IMG') return;
    if (target.getAttribute('data-art-fallback') !== '1') return;
    replaceImgWithSvg(target);
  }, true);
}

export function attachArtFallbacks(root) {
  if (typeof document === 'undefined') return;
  ensureErrorListener();
  const scope = root && typeof root.querySelectorAll === 'function' ? root : document;
  const imgs = scope.querySelectorAll('img[data-art-fallback="1"]');
  for (const img of imgs) {
    if (img.complete && img.naturalWidth === 0) {
      replaceImgWithSvg(img);
    }
  }
}

export function renderArt(artId, opts = {}) {
  ensureErrorListener();
  if (hasPictureAsset(artId)) {
    const src = pictureItems[artId];
    const decorative = opts.decorative === true;
    const altText = opts.alt !== undefined ? String(opts.alt) : defaultAlt(artId);
    const className = opts.className ? ` class="${escapeAttr(opts.className)}"` : '';
    const width = opts.width ? ` width="${escapeAttr(opts.width)}"` : '';
    const height = opts.height ? ` height="${escapeAttr(opts.height)}"` : '';
    const a11y = decorative
      ? ' alt="" aria-hidden="true"'
      : ` alt="${escapeAttr(altText)}"`;
    const meta = [
      `data-art-id="${escapeAttr(artId)}"`,
      'data-art-fallback="1"',
      opts.className ? `data-art-class="${escapeAttr(opts.className)}"` : '',
      opts.alt !== undefined ? `data-art-alt="${escapeAttr(altText)}"` : '',
      decorative ? 'data-art-decorative="1"' : '',
      opts.width ? `data-art-width="${escapeAttr(opts.width)}"` : '',
      opts.height ? `data-art-height="${escapeAttr(opts.height)}"` : '',
    ].filter(Boolean).join(' ');
    return `<img src="${escapeAttr(src)}"${width}${height}${className}${a11y} ${meta} loading="eager" decoding="async">`;
  }
  return renderArtSvg(artId, opts);
}

ensureErrorListener();
