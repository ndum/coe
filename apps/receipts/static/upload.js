// Sends every chosen file straight to S3. The API signs one form per file, S3 checks key, type and
// size and reports the new file to the queue, the worker checks it like any other receipt
const form = document.querySelector("form[data-direct]");
if (form) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const files = [...form.querySelector("input[type=file]").files];
    const category = form.querySelector("select").value;
    let added = 0;
    let refused = Math.max(0, files.length - 10);
    form.querySelector("button").disabled = true;
    for (const file of files.slice(0, 10)) {
      const signed = await fetch(form.dataset.direct, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ name: file.name, size: file.size, category }),
      });
      if (!signed.ok) {
        refused += 1;
        continue;
      }
      const { url, fields } = await signed.json();
      const data = new FormData();
      for (const [name, value] of Object.entries(fields)) data.append(name, value);
      // S3 wants the file as the last field of the form
      data.append("file", file);
      const sent = await fetch(url, { method: "POST", body: data }).catch(() => null);
      if (sent && sent.ok) added += 1;
      else refused += 1;
    }
    location.href = `${location.pathname}?added=${added}&refused=${refused}`;
  });
}
