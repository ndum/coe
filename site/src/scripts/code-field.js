/**
 * <lt-code-field>: the field «Dein Kürzel» / "Your code" from components/CodeField.astro.
 *
 * The pages write the example code abc in their commands. A student who enters a valid code sees it
 * in every code block and every inline code instead, and the copy buttons copy it. The code stays in
 * localStorage, so every page and every later visit start with it, and an empty field brings back abc.
 * An invalid entry changes nothing on the page, the field says which rule it breaks.
 *
 * Starlight shows the field twice, in the header on wide screens and in the mobile menu on narrow
 * ones, so both instances show the same state. A field applies the stored code whenever it connects,
 * on a full page load as well as on a page that a client-side router swaps in.
 */
import { applyCode, checkCode } from './code-field-core.js';

const STORAGE_KEY = 'coe:code';
/** The fields currently in the document */
const fields = new Set();
let counter = 0;
let pending = false;

const storage = {
  get() {
    try {
      const { code, problem } = checkCode(localStorage.getItem(STORAGE_KEY));
      return problem ? '' : code;
    } catch {
      return ''; // storage blocked (private mode, policy): the field still works on the open page
    }
  },
  set(code) {
    try {
      if (code) localStorage.setItem(STORAGE_KEY, code);
      else localStorage.removeItem(STORAGE_KEY);
    } catch {
      /* ignore */
    }
  },
};

/** Puts the stored code into every field and into the page */
function restore() {
  const code = storage.get();
  for (const field of fields) field.show(code, null);
  applyCode(document, code);
}

/** Both fields connect at once on load, one pass over the page is enough */
function queueRestore() {
  if (pending) return;
  pending = true;
  queueMicrotask(() => {
    pending = false;
    restore();
  });
}

class LtCodeField extends HTMLElement {
  connectedCallback() {
    fields.add(this);
    if (!this.input) this.#build();
    queueRestore();
  }

  disconnectedCallback() {
    fields.delete(this);
  }

  /** Shows a value and the message of a problem, a value of null keeps what the field holds */
  show(value, problem) {
    if (value !== null && this.input.value !== value) this.input.value = value;
    this.message.textContent = problem ? (this.dataset[problem] ?? '') : '';
    if (problem) this.input.setAttribute('aria-invalid', 'true');
    else this.input.removeAttribute('aria-invalid');
  }

  #build() {
    this.input = this.querySelector('input');
    this.message = this.querySelector('.lt-code-message');
    const hint = this.querySelector('.lt-code-hint');
    // The header and the mobile menu each hold a field, so every instance numbers its own ids
    counter += 1;
    hint.id = `lt-code-hint-${counter}`;
    this.message.id = `lt-code-message-${counter}`;
    this.input.setAttribute('aria-describedby', `${hint.id} ${this.message.id}`);
    this.input.addEventListener('input', () => this.#update(false));
    // change follows Enter and leaving the field
    this.input.addEventListener('change', () => this.#update(true));
  }

  #update(committed) {
    const typed = this.input.value;
    const { code, problem } = checkCode(typed);
    if (problem) {
      // A code that is too short may still grow, that message waits until Enter or leaving the field
      const shown = problem === 'short' && !committed ? null : problem;
      for (const field of fields) field.show(field === this ? null : typed, shown);
      return;
    }
    storage.set(code);
    applyCode(document, code);
    // While typing the field keeps its text and caret, at the end it shows the code as the checks read it
    for (const field of fields) field.show(committed || field !== this ? code : null, null);
  }
}

// Another tab changed the code, or the page comes back from the back/forward cache with an old state
addEventListener('storage', (event) => {
  if (event.key === STORAGE_KEY || event.key === null) restore();
});
addEventListener('pageshow', (event) => {
  if (event.persisted) restore();
});

if (!customElements.get('lt-code-field')) customElements.define('lt-code-field', LtCodeField);
