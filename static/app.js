const el = id => document.getElementById(id);
const input = el("file"), output = el("output"), statusLine = el("status");
let busy = false, filename = "Dokument";
function status(message, error = false) {
  statusLine.textContent = message;
  statusLine.classList.toggle("error", error);
}
function refresh() {
  el("copy").disabled = el("save").disabled = !output.value;
}
async function readFile(file) {
  if (busy || !file) return;
  if (file.size > 32 * 1024 * 1024) return status("Die Datei überschreitet das Limit von 32 MiB.", true);
  busy = el("pick").disabled = true;
  status(file.name + " wird ausgelesen …");
  try {
    const response = await fetch("/api/read", {method:"POST", body:file});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Die Datei konnte nicht gelesen werden.");
    filename = file.name.replace(/\.[^.]+$/, "");
    output.value = result.pages.join("\n\n");
    output.readOnly = false;
    refresh();
    status(file.name + " · " + (output.value.trim() ? result.pages.length + (result.pages.length === 1 ? " Seite ausgelesen." : " Seiten ausgelesen.") : "Kein Text erkannt."));
  } catch (error) {
    status(error.message, true);
  } finally {
    busy = el("pick").disabled = false;
  }
}
el("pick").onclick = () => input.click();
input.onchange = () => {readFile(input.files[0]); input.value = "";};
window.ondragover = event => {event.preventDefault(); el("drop").classList.add("drag");};
window.ondragleave = event => {if (!event.relatedTarget) el("drop").classList.remove("drag");};
window.ondrop = event => {
  event.preventDefault();
  el("drop").classList.remove("drag");
  if (event.dataTransfer.files.length !== 1) return status("Bitte eine Datei auf einmal ablegen.", true);
  readFile(event.dataTransfer.files[0]);
};
output.oninput = refresh;
el("copy").onclick = async () => {
  try {await navigator.clipboard.writeText(output.value); status("Text kopiert.");}
  catch {output.select(); status("Text markiert. Zum Kopieren ⌘C oder Strg+C drücken.");}
};
el("save").onclick = () => {
  const url = URL.createObjectURL(new Blob([output.value], {type:"text/plain;charset=utf-8"}));
  const link = document.createElement("a");
  link.href = url; link.download = filename + ".txt"; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
