"use strict";
const select = document.getElementById("case");
const status = document.getElementById("status");
const example = document.getElementById("example");

function element(tag, value) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  return node;
}

function renderInteraction(item) {
  const interaction = item.interaction;
  const fieldset = element("fieldset");
  fieldset.append(element("legend", interaction.question));
  const result = element("p");
  result.className = "choice-result";
  result.setAttribute("role", "status");
  const prompt = element("pre");
  prompt.hidden = true;
  for (const option of interaction.options) {
    const label = element("label");
    label.className = "choice";
    const radio = element("input");
    radio.type = "radio";
    radio.name = interaction.id;
    radio.value = option.id;
    radio.addEventListener("change", () => {
      if (option.id === "recommend") {
        const recommendation = interaction.recommendation;
        const suggested = interaction.options.find(candidate => candidate.id === recommendation.option_id);
        result.textContent = "Recomendación de este ejemplo: " + suggested.label + ". " + recommendation.reason + " Puedes elegirla o pedir otra alternativa.";
        prompt.textContent = item.prompt + "\nNo estoy seguro. Explícame las alternativas y recomiéndame una opción antes de continuar.";
      } else {
        result.textContent = "Has aclarado tu objetivo: " + option.label + ". El asistente revisaría esta preferencia al preparar el plan.";
        prompt.textContent = item.prompt + "\nPrefiero esta opción: " + option.label + ". Prepara un plan para revisión.";
      }
      prompt.hidden = false;
    });
    label.append(radio, element("span", option.label));
    fieldset.append(label);
  }
  fieldset.append(result, prompt, element("small", "Simulación: elegir una opción no autoriza ni ejecuta cambios."));
  return fieldset;
}

const kinds = {
  "deterministic": "Determinista — comprobación o comando controlado",
  "non-deterministic": "No determinista — criterio del agente",
  "human": "Decisión humana"
};

function renderTechnical(item) {
  const panel = element("details");
  panel.append(element("summary", "Ver el flujo técnico de este ejemplo"));
  const body = element("div");
  panel.append(body);
  panel.addEventListener("toggle", async () => {
    if (!panel.open || body.dataset.loaded) return;
    body.dataset.loaded = "true";
    body.replaceChildren(element("p", "Cargando recorrido…"));
    try {
      const response = await fetch("../source/explorer-scenarios.json");
      if (!response.ok) throw new Error("Missing scenarios");
      const model = await response.json();
      const scenario = model.scenarios.find(s => s.id === item.simulation.scenario_ref);
      if (!scenario) throw new Error("Unknown scenario");
      const byId = new Map(scenario.steps.map(step => [step.id, step]));
      const seen = new Set();
      const list = element("ol");
      for (let id = scenario.entry; id !== null;) {
        if (seen.has(id) || !byId.has(id)) throw new Error("Invalid transition");
        seen.add(id);
        const step = byId.get(id);
        const li = element("li");
        li.append(element("h4", step.title), element("p", kinds[step.kind]));
        const link = element("a", "Componente: " + step.component);
        link.href = "../gde/" + encodeURIComponent(step.component) + ".html#read";
        li.append(link, element("p", "Acción: " + step.action), element("p", "Archivos: " + step.files.join(", ")),
          element("p", "Contrato (" + step.contract.type + "): " + step.contract.required_result),
          element("p", "Si falla: " + step.on_failure.condition));
        list.append(li);
        id = step.next;
      }
      body.replaceChildren(element("h3", scenario.title), element("p", scenario.description),
        element("p", "Skills relacionadas: " + scenario.usage.skills.join(", ")), list);
    } catch {
      body.replaceChildren(element("p", "No se pudo cargar el recorrido técnico. Cierra y vuelve a abrir para reintentar."));
      delete body.dataset.loaded;
    }
  });
  return panel;
}

function render(item) {
  example.replaceChildren(element("h3", item.title), element("h4", "Qué pedir al asistente"), element("pre", item.prompt));
  const copy = element("button", "Copiar prompt");
  copy.type = "button";
  copy.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(item.prompt); status.textContent = "Prompt copiado."; }
    catch { status.textContent = "No se pudo copiar. Selecciona el texto del prompt manualmente."; }
  });
  example.append(copy, element("h4", "Si el agente necesita más información"), renderInteraction(item));
  for (const [label, key] of [["Qué preparar","prepare"],["Qué hace GAICA","agent"],["Cómo comprobarlo","check"],["Si algo falla","if_blocked"],["Cuándo intervenir","approval"]]) {
    example.append(element("h4", label), element("p", item.walkthrough[key]));
  }
  if (item.simulation.scenario_ref) example.append(renderTechnical(item));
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
