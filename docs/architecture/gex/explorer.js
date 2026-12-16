"use strict";
const select = document.getElementById("case");
const status = document.getElementById("status");
const example = document.getElementById("example");
function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}
function render(item) {
  example.replaceChildren(element("h3", item.title), element("h4", "Qué pedir al asistente"), element("pre", item.prompt));
  const copy = element("button", "Copiar prompt");
  copy.type = "button";
  copy.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(item.prompt); status.textContent = "Prompt copiado."; }
    catch { status.textContent = "No se pudo copiar. Selecciona el texto del prompt manualmente."; }
  });
  example.append(copy);
  for (const [label, key] of [["Qué preparar","prepare"],["Qué hace GAICA","agent"],["Cómo comprobarlo","check"],["Si algo falla","if_blocked"],["Cuándo intervenir","approval"]]) {
    example.append(element("h4", label), element("p", item.walkthrough[key]));
  }
  example.hidden = false;
}
async function load() {
  try {
    const response = await fetch("../source/interaction-use-cases.json");
    if (!response.ok) throw new Error("Catalog unavailable");
    const model = await response.json();
    if (model.version !== 1 || !Array.isArray(model.cases) || !model.cases.length) throw new Error("Invalid catalog");
    for (const item of model.cases) {
      const option = element("option", item.title);
      option.value = item.id;
      select.append(option);
    }
    select.addEventListener("change", () => { status.textContent = ""; render(model.cases.find(item => item.id === select.value)); });
    select.disabled = false;
    status.textContent = model.cases.length + " ejemplos disponibles.";
    render(model.cases[0]);
  } catch {
    status.textContent = "No se pudo cargar el catálogo. Recarga la página para volver a intentarlo.";
  }
}
load();
