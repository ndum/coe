import assert from 'node:assert/strict';
import { test } from 'node:test';

import { applyCode, checkCode, CODE_PATTERN, replaceExample, replaceInPieces } from '../src/scripts/code-field-core.js';

// A stand-in for the few DOM features applyCode uses: child nodes, text data, class names, attributes
// and querySelectorAll with a tag, a class or a tag with an attribute
const text = (data) => ({ nodeType: 3, data });

function element(tag, attributes = {}, ...children) {
  const node = {
    nodeType: 1,
    tagName: tag.toUpperCase(),
    attributes: { ...attributes },
    childNodes: children.map((child) => (typeof child === 'string' ? text(child) : child)),
    getAttribute: (name) => node.attributes[name] ?? null,
    setAttribute: (name, value) => {
      node.attributes[name] = String(value);
    },
    querySelectorAll(selector) {
      const [, name, className, attribute] = /^([a-z]*)(?:\.([\w-]+))?(?:\[([\w-]+)\])?$/.exec(selector);
      const found = [];
      const visit = (parent) => {
        for (const child of parent.childNodes) {
          if (child.nodeType !== 1) continue;
          const classes = (child.attributes.class ?? '').split(' ');
          if (
            (!name || child.tagName === name.toUpperCase()) &&
            (!className || classes.includes(className)) &&
            (!attribute || attribute in child.attributes)
          ) {
            found.push(child);
          }
          visit(child);
        }
      };
      visit(node);
      return found;
    },
  };
  return node;
}

/** The text of a node as a reader sees it, lines of a code block on their own lines */
function textOf(node) {
  if (node.nodeType === 3) return node.data;
  const lines = node.childNodes.filter((child) => child.nodeType === 1 && child.attributes.class === 'ec-line');
  if (lines.length > 0) return lines.map(textOf).join('\n');
  return node.childNodes.map(textOf).join('');
}

/** A code block as Expressive Code renders it, one element per line and a span per token */
function codeBlock(lines) {
  const code = element(
    'code',
    {},
    ...lines.map((tokens) => element('div', { class: 'ec-line' }, element('div', { class: 'code' }, ...tokens.map((token) => element('span', {}, token))))),
  );
  const copy = element('button', { 'data-code': lines.map((tokens) => tokens.join('')).join('\u007f') });
  return { code, copy, block: element('div', { class: 'expressive-code' }, element('pre', {}, code), copy) };
}

function page() {
  const { code, copy, block } = codeBlock([
    ['ACCOUNT', '=', '$(', 'aws', ' ', 'sts', ' ', 'get-caller-identity', ')'],
    ['aws', ' ', 's3api', ' ', 'create-bucket', ' ', '--bucket', ' ', '"', 'coe-abc-tags-', '$ACCOUNT', '"'],
    ['  ', '--tagging', ' ', "'", 'TagSet=[{Key=owner,Value=ab', 'c}]', "'"],
    ['echo ', 'abc'],
    ['def', ' xabc ', 'abc', 'd'],
  ]);
  const inline = element('code', {}, 'coe-abc-vpc');
  const prose = element('p', {}, 'Die VPC ', inline, ' mit abc im Text');
  const figure = element('img', { alt: 'Die VPC coe-abc-vpc' });
  return { root: element('main', {}, prose, figure, block), code, copy, inline, prose, figure };
}

const ORIGINAL = [
  'ACCOUNT=$(aws sts get-caller-identity)',
  'aws s3api create-bucket --bucket "coe-abc-tags-$ACCOUNT"',
  "  --tagging 'TagSet=[{Key=owner,Value=abc}]'",
  'echo abc',
  'def xabc abcd',
].join('\n');

test('a valid code is lower case and trimmed like the checks read it', () => {
  assert.deepEqual(checkCode(' MMuster '), { code: 'mmuster', problem: null });
  assert.deepEqual(checkCode('ab'), { code: 'ab', problem: null });
  assert.deepEqual(checkCode('a1b2c3d4e5f6'), { code: 'a1b2c3d4e5f6', problem: null });
  assert.deepEqual(checkCode(''), { code: '', problem: null });
  assert.deepEqual(checkCode(null), { code: '', problem: null });
});

test('an invalid code names the rule it breaks', () => {
  assert.equal(checkCode('m-muster').problem, 'chars');
  assert.equal(checkCode('müller').problem, 'chars');
  assert.equal(checkCode('max muster').problem, 'chars');
  assert.equal(checkCode('1abc').problem, 'start');
  assert.equal(checkCode('m').problem, 'short');
  assert.equal(checkCode('mmusterfrau1').problem, null);
  assert.equal(checkCode('mmusterfrau12').problem, 'long');
});

test('the field accepts exactly the codes the checks accept', () => {
  for (const typed of ['ab', 'a', 'a1', '1a', 'abcdefghijkl', 'abcdefghijklm', 'Ab_c', 'x9', 'zz-top', 'é1', '  q7  ']) {
    const { code, problem } = checkCode(typed);
    assert.equal(problem === null, CODE_PATTERN.test(code), typed);
  }
});

test('only the whole word abc is replaced', () => {
  assert.equal(replaceExample('coe-abc-tags Value=abc COE_CODE=abc', 'mm'), 'coe-mm-tags Value=mm COE_CODE=mm');
  assert.equal(replaceExample('abcd xabc 0123abcd abc_x', 'mm'), 'abcd xabc 0123abcd abc_x');
  assert.equal(replaceExample('coe-abc', ''), 'coe-abc');
});

test('a word is found across the tokens of a line', () => {
  assert.deepEqual(replaceInPieces(['coe-', 'abc', '-vpc'], 'mm'), ['coe-', 'mm', '-vpc']);
  // The word starts in one token and ends in the next, the first gets the code
  assert.deepEqual(replaceInPieces(['Value=ab', 'c}'], 'mm'), ['Value=mm', '}']);
  // Letters in the next or the previous token make it another word
  assert.deepEqual(replaceInPieces(['abc', 'd'], 'mm'), ['abc', 'd']);
  assert.deepEqual(replaceInPieces(['x', 'abc'], 'mm'), ['x', 'abc']);
  assert.deepEqual(replaceInPieces(['abc', ' abc'], ''), ['abc', ' abc']);
});

test('the code shows in code blocks split into tokens and in inline code, nowhere else', () => {
  const { root, code, inline, prose, figure } = page();
  applyCode(root, 'mmuster');
  assert.equal(
    textOf(code),
    [
      'ACCOUNT=$(aws sts get-caller-identity)',
      'aws s3api create-bucket --bucket "coe-mmuster-tags-$ACCOUNT"',
      "  --tagging 'TagSet=[{Key=owner,Value=mmuster}]'",
      'echo mmuster',
      'def xabc abcd',
    ].join('\n'),
  );
  assert.equal(textOf(inline), 'coe-mmuster-vpc');
  assert.equal(textOf(prose), 'Die VPC coe-mmuster-vpc mit abc im Text');
  assert.equal(figure.getAttribute('alt'), 'Die VPC coe-abc-vpc');
});

test('the copy button copies the code and keeps its line breaks', () => {
  const { root, copy } = page();
  applyCode(root, 'mmuster');
  const lines = copy.getAttribute('data-code').split('\u007f');
  assert.equal(lines.length, 5);
  assert.equal(lines[1], 'aws s3api create-bucket --bucket "coe-mmuster-tags-$ACCOUNT"');
  assert.equal(lines[3], 'echo mmuster');
  assert.equal(lines[4], 'def xabc abcd');
});

test('a second code starts again from abc', () => {
  const { root, code, copy, inline } = page();
  // A code that contains abc would otherwise be replaced inside itself
  applyCode(root, 'abcd');
  applyCode(root, 'xy1');
  assert.equal(textOf(code), ORIGINAL.replace(/\babc\b/g, 'xy1'));
  assert.equal(textOf(inline), 'coe-xy1-vpc');
  assert.equal(copy.getAttribute('data-code'), ORIGINAL.replace(/\babc\b/g, 'xy1').replaceAll('\n', '\u007f'));
});

test('an empty field brings back abc everywhere', () => {
  const { root, code, copy, inline } = page();
  const before = copy.getAttribute('data-code');
  applyCode(root, 'mmuster');
  applyCode(root, '');
  assert.equal(textOf(code), ORIGINAL);
  assert.equal(textOf(inline), 'coe-abc-vpc');
  assert.equal(copy.getAttribute('data-code'), before);
  // abc itself as the code changes nothing either
  applyCode(root, 'abc');
  assert.equal(textOf(code), ORIGINAL);
});
