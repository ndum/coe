/**
 * The personal code in the commands of the pages.
 *
 * The Markdown sources write the example code abc in every command and every name. The field
 * «Dein Kürzel» / "Your code" (code-field.js) puts the code of the student in its place, in the text of
 * every <code> element and in the text that the copy buttons of Expressive Code copy. This module
 * holds the rule for a code and the replacement, the tests of the site run it in Node with a small
 * stand-in for the DOM.
 */

/** The example code of the Markdown sources */
export const EXAMPLE_CODE = 'abc';

/** The rule of the checks for COE_CODE: 2 to 12 lowercase letters and digits, a letter first */
export const CODE_PATTERN = /^[a-z][a-z0-9]{1,11}$/;

// Only the whole word, so names such as abcd, xabc or the ID 0123abcd keep their letters
const EXAMPLE_WORD = /\babc\b/g;

/** Lower case and trimmed like the checks read COE_CODE, so «MMuster » and «mmuster» are the same code */
export function normalizeCode(raw) {
  return String(raw ?? '').trim().toLowerCase();
}

/** The first rule a code breaks, so the field can say why it does not take it */
function problemOf(code) {
  if (/[^a-z0-9]/.test(code)) return 'chars';
  if (!/^[a-z]/.test(code)) return 'start';
  if (code.length > 12) return 'long';
  if (code.length < 2) return 'short';
  return null;
}

/**
 * Normalizes a typed code and names the first rule it breaks, as chars, start, long or short.
 * An empty field breaks no rule, it brings back the example code.
 */
export function checkCode(raw) {
  const code = normalizeCode(raw);
  return { code, problem: code === '' ? null : problemOf(code) };
}

/** Puts the code in place of every whole word abc. Without a code the text stays as it is */
export function replaceExample(text, code) {
  if (!code || code === EXAMPLE_CODE) return text;
  // A function as replacement, so that no character of the code acts as a pattern such as $&
  return text.replace(EXAMPLE_WORD, () => code);
}

/**
 * Replaces the example code in the pieces of one line. Expressive Code splits a line into many
 * tokens, so the letters before and after the word, or even the word itself, may sit in other pieces.
 * The word boundaries are therefore found in the whole line. The piece where a word starts gets the
 * code, the other pieces of that word lose their letters, and every piece keeps its place.
 */
export function replaceInPieces(pieces, code) {
  if (!code || code === EXAMPLE_CODE) return [...pieces];
  const starts = [];
  let length = 0;
  for (const piece of pieces) {
    starts.push(length);
    length += piece.length;
  }
  const edits = pieces.map(() => []);
  for (const match of pieces.join('').matchAll(EXAMPLE_WORD)) {
    const from = match.index;
    const to = from + match[0].length;
    let first = true;
    pieces.forEach((piece, i) => {
      const start = Math.max(from, starts[i]);
      const end = Math.min(to, starts[i] + piece.length);
      if (start >= end) return;
      edits[i].push([start - starts[i], end - starts[i], first ? code : '']);
      first = false;
    });
  }
  return pieces.map((piece, i) => {
    let result = '';
    let at = 0;
    for (const [start, end, insert] of edits[i]) {
      result += piece.slice(at, start) + insert;
      at = end;
    }
    return result + piece.slice(at);
  });
}

// The text before the first change of every changed node and copy button. A second code and the empty
// field start again from abc, so a code such as abcd is never replaced inside itself
const originalTexts = new WeakMap();
const originalCopies = new WeakMap();

/** The text nodes below a node in document order */
function textNodes(node, found = []) {
  for (const child of node.childNodes) {
    if (child.nodeType === 3) found.push(child);
    else if (child.nodeType === 1) textNodes(child, found);
  }
  return found;
}

function replaceInLine(nodes, code) {
  const originals = nodes.map((node) => originalTexts.get(node) ?? node.data);
  if (!originals.join('').includes(EXAMPLE_CODE)) return;
  const texts = replaceInPieces(originals, code);
  nodes.forEach((node, i) => {
    if (node.data === texts[i]) return;
    if (!originalTexts.has(node)) originalTexts.set(node, node.data);
    node.data = texts[i];
  });
}

/**
 * Shows the code in place of abc below root, an empty code brings back abc. It changes only the text
 * inside <code> elements and the attribute data-code of the copy buttons of Expressive Code. Alt texts,
 * figures, the rest of the page and the search index keep abc.
 */
export function applyCode(root, code) {
  for (const element of root.querySelectorAll('code')) {
    // A code block of Expressive Code holds one element per line and no line breaks as text, so each
    // line counts on its own. Inline code is one line
    const lines = [...element.querySelectorAll('.ec-line')];
    for (const line of lines.length > 0 ? lines : [element]) replaceInLine(textNodes(line), code);
  }
  // The copy button copies data-code with every line break written as U+007F, which is no word character
  for (const button of root.querySelectorAll('button[data-code]')) {
    if (!originalCopies.has(button)) originalCopies.set(button, button.getAttribute('data-code'));
    const text = replaceExample(originalCopies.get(button), code);
    if (button.getAttribute('data-code') !== text) button.setAttribute('data-code', text);
  }
}
