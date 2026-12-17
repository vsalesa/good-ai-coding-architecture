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
  "deterministic": "Determinista",
  "non-deterministic": "No determinista",
  "hybrid": "Híbrida",
  "unknown": "No verificada / externa",
  "human": "Decisión humana"
};
const contractStatuses = {
  "implemented": "Implementado en GAICA",
  "conditional-host": "Depende de la integración del host",
  "not-enforced": "Orientación, no contrato ejecutable",
  "not-verified-for-example": "Externo; no verificado para este ejemplo"
};

// WebKit limits frequent History API calls. Coalesce rapid step/case changes
// and flush before following an atlas link; persistence must never block rendering.
let pendingLocation;
let locationTimer;
function flushRemember() {
  clearTimeout(locationTimer);
  locationTimer = undefined;
  if (!pendingLocation) return;
  const url = new URL(location.href);
  url.searchParams.set("case", pendingLocation.caseId);
  if (pendingLocation.stepId) url.searchParams.set("step", pendingLocation.stepId);
  else url.searchParams.delete("step");
  try {
    if (url.href !== location.href) history.replaceState(null, "", url);
    pendingLocation = undefined;
  } catch {
    // A throttled or unavailable History API must not break the walkthrough.
    locationTimer = setTimeout(flushRemember, 1000);
  }
}
function remember(caseId, stepId) {
  pendingLocation = {caseId, stepId};
  clearTimeout(locationTimer);
  locationTimer = setTimeout(flushRemember, 400);
}
window.addEventListener("pagehide", flushRemember);

function evidenceLink(ref, revision) {
  const link = element("a", ref.path + ":" + ref.line + (ref.symbol ? " — " + ref.symbol : ""));
  link.href = "https://github.com/vsalesa/good-ai-coding-architecture/blob/" + revision + "/" +
    ref.path.split("/").map(encodeURIComponent).join("/") + "#L" + ref.line;
  return link;
}

function renderContracts(model, pattern) {
  const panel = element("details");
  panel.className = "contract-evidence";
  panel.append(element("summary", "Contratos y garantías verificables"));
  panel.addEventListener("toggle", () => {
    if (!panel.open || panel.dataset.loaded) return;
    panel.dataset.loaded = "true";
    for (const id of pattern.contract_refs) {
      const c = model.contracts[id];
      const block = element("div");
      block.className = "contract-definition";
      block.append(element("h5", c.title), element("p", contractStatuses[c.status] + " · " + c.form),
        element("p", "Entradas: " + c.inputs.join("; ")),
        element("p", "Salidas: " + c.outputs.join("; ")),
        element("p", "Antes: " + c.validation_before),
        element("p", "Después: " + c.validation_after),
        element("p", "Fallo: " + c.failure),
        element("p", "Recuperación: " + c.retry),
        element("p", "Límites: " + c.limitations),
        element("small", c.version));
      const refs = element("ul");
      for (const ref of c.evidence) {
        const li = element("li");
        li.append(evidenceLink(ref, model.evidence_revision));
        refs.append(li);
      }
      block.append(refs);
      for (const sample of c.examples) {
        block.append(element("h6", sample.label),
          element("pre", JSON.stringify(sample.input, null, 2)),
          element("p", "Resultado esperado: " + sample.expected),
          element("small", sample.scope), evidenceLink(sample.evidence, model.evidence_revision));
      }
      panel.append(block);
    }
  });
  return panel;
}

let technicalData;
function fetchModel(path) {
  return fetch(path).then(response => {
    if (!response.ok) throw new Error("Missing model");
    return response.json();
  });
}

function loadTechnicalData() {
  if (!technicalData) {
    technicalData = Promise.all([
      fetchModel("../source/explorer-scenarios.json"),
      fetchModel("../source/explorer-activation.json"),
      fetchModel("../source/explorer-contracts.json")
    ]).catch(error => {
      technicalData = undefined;
      throw error;
    });
  }
  return technicalData;
}

function atlasLink(component, label) {
  const link = element("a", label);
  link.href = "../gde/" + encodeURIComponent(component) + ".html#read";
  link.addEventListener("click", flushRemember);
  return link;
}

function renderActivation(activation, scenario, ordered) {
  const mapping = activation.scenarios[scenario.id];
  if (!mapping) throw new Error("Missing activation mapping");
  const involved = new Set(ordered.map(step => mapping[step.id]));
  if (involved.has(undefined)) throw new Error("Missing step mapping");
  const panel = element("details");
  panel.className = "activation-map";
  panel.append(element("summary", "Ver el mapa de activación del atlas"));
  panel.append(element("p", "Capas del atlas GDE en su orden original. «No mostrado» significa que este recorrido no incluye ese componente explícitamente; no demuestra que nunca participe en una ejecución real."));
  const overview = atlasLink("index", "Abrir diagrama general de GDE");
  panel.append(overview);
  const cards = new Map();
  for (const layer of activation.groups) {
    const group = element("section");
    group.className = "activation-layer";
    group.append(element("h4", layer.name));
    const grid = element("div");
    grid.className = "activation-grid";
    for (const member of layer.members) {
      const tile = element("div");
      tile.className = "activation-tile";
      tile.dataset.component = member.id;
      const label = element("span");
      label.className = "activation-state";
      tile.append(atlasLink(member.id, member.name), label);
      grid.append(tile);
      cards.set(member.id, {tile, label});
    }
    group.append(grid);
    panel.append(group);
  }
  function select(step) {
    const active = mapping[step.id];
    for (const [id, card] of cards) {
      const current = id === active;
      card.tile.dataset.activation = current ? "current" : involved.has(id) ? "involved" : "not-shown";
      card.label.textContent = current ? "Paso actual" : involved.has(id) ? "En el recorrido" : "No mostrado";
      if (current) card.tile.setAttribute("aria-current", "step");
      else card.tile.removeAttribute("aria-current");
    }
  }
  return {panel, select};
}

function renderWalkthrough(scenario, activation, contracts, caseId, initialStepId) {
  const byId = new Map(scenario.steps.map(step => [step.id, step]));
  const seen = new Set();
  const ordered = [];
  for (let id = scenario.entry; id !== null;) {
    if (seen.has(id) || !byId.has(id)) throw new Error("Invalid transition");
    seen.add(id);
    const step = byId.get(id);
    ordered.push(step);
    id = step.next;
  }
  if (ordered.length !== byId.size) throw new Error("Unreachable step");
  const map = renderActivation(activation, scenario, ordered);
  const body = element("div");
  body.className = "technical-walkthrough";
  const progress = element("p");
  progress.className = "step-progress";
  progress.setAttribute("role", "status");
  const nav = element("div");
  nav.className = "step-nav";
  const previous = element("button", "Anterior");
  const next = element("button", "Siguiente");
  previous.type = next.type = "button";
  nav.append(previous, next);

  const index = element("details");
  index.className = "step-index";
  index.append(element("summary", "Índice de pasos"));
  const list = element("ol");
  list.className = "technical-steps";
  index.append(list);
  const content = element("div");
  content.className = "step-content";
  const buttons = [];
  const sections = [];
  const failures = [];
  for (const [i, step] of ordered.entries()) {
    const li = element("li");
    const button = element("button", step.title);
    button.type = "button";
    button.addEventListener("click", () => {
      selectStep(i);
      sections[i].focus();
      sections[i].scrollIntoView({block: "start"});
    });
    li.append(button);
    list.append(li);
    buttons.push(button);

    const section = element("section");
    section.className = "technical-step";
    section.tabIndex = -1;
    section.id = scenario.id + "-step-" + step.id;
    button.setAttribute("aria-controls", section.id);
    const binding = contracts.transitions[scenario.id][step.id];
    const pattern = contracts.patterns[binding.pattern];
    const failure = element("div");
    failure.className = "failure-branch";
    failure.hidden = true;
    failure.setAttribute("role", "status");
    failure.append(element("p", "Bloqueado (simulación): " + step.on_failure.condition),
      element("p", "Qué haría GAICA o el agente: " + pattern.alternative),
      element("p", "Para volver a este recorrido: " + byId.get(binding.failure_target).title +
        ". En un proyecto real, verifica los requisitos; puede requerir una nueva revisión."));
    const toggle = element("button", "Explorar fallo (simulación)");
    toggle.type = "button";
    toggle.setAttribute("aria-expanded", "false");
    failure.id = section.id + "-failure";
    toggle.setAttribute("aria-controls", failure.id);
    toggle.addEventListener("click", () => {
      failure.hidden = !failure.hidden;
      toggle.textContent = failure.hidden ? "Explorar fallo (simulación)" : "Volver al recorrido";
      toggle.setAttribute("aria-expanded", String(!failure.hidden));
      next.disabled = !failure.hidden || selected === ordered.length - 1;
    });
    failures.push({failure, toggle});
    section.append(element("h4", step.title),
      atlasLink(step.component, "Componente: " + step.component),
      element("p", "Acción: " + step.action),
      element("p", "Archivos: " + (step.files.length ? step.files.join(", ") : "No hay ficheros concretos en este paso.")),
      element("p", "Quién actúa: " + pattern.actor),
      element("p", "Ejecución: " + kinds[pattern.execution] + ". Selección del siguiente paso: " + kinds[pattern.selection] + "."),
      element("p", "Quién selecciona: " + pattern.selector),
      element("p", "Contrato ilustrativo: " + step.contract.required_result),
      element("p", "Condición de éxito: " + pattern.success_condition),
      element("p", "Si el resultado esperado se cumple: " + (byId.get(binding.next)?.title || "fin de este recorrido ilustrativo")),
      element("small", "Límite: " + pattern.limitation),
      renderContracts(contracts, pattern), toggle, failure);
    content.append(section);
    sections.push(section);
  }

  let selected = 0;
  function selectStep(i) {
    selected = Math.max(0, Math.min(i, ordered.length - 1));
    for (const {failure, toggle} of failures) {
      failure.hidden = true;
      toggle.textContent = "Explorar fallo (simulación)";
      toggle.setAttribute("aria-expanded", "false");
    }
    for (const [j, section] of sections.entries()) {
      section.hidden = j !== selected;
      if (j === selected) buttons[j].setAttribute("aria-current", "step");
      else buttons[j].removeAttribute("aria-current");
    }
    progress.textContent = "Paso " + (selected + 1) + " de " + ordered.length;
    previous.disabled = selected === 0;
    next.disabled = selected === ordered.length - 1;
    map.select(ordered[selected]);
    remember(caseId, ordered[selected].id);
  }
  previous.addEventListener("click", () => selectStep(selected - 1));
  next.addEventListener("click", () => selectStep(selected + 1));
  body.append(element("h3", scenario.title), element("p", scenario.description),
    element("p", "Skills relacionadas: " + scenario.usage.skills.join(", ")),
    element("p", "Antes de empezar: " + scenario.usage.prerequisites.join("; ")),
    progress, nav, content, index, map.panel);
  selectStep(Math.max(0, ordered.findIndex(step => step.id === initialStepId)));
  return body;
}

function renderTechnical(item, initialStepId) {
  const panel = element("details");
  panel.append(element("summary", "Ver el flujo técnico de este ejemplo"));
  const body = element("div");
  panel.append(body);
  panel.addEventListener("toggle", async () => {
    if (!panel.open || body.dataset.loaded) return;
    body.dataset.loaded = "true";
    body.replaceChildren(element("p", "Cargando recorrido…"));
    try {
      const [model, activation, contracts] = await loadTechnicalData();
      if (!panel.isConnected) return;
      const scenario = model.scenarios.find(s => s.id === item.simulation.scenario_ref);
      if (!scenario) throw new Error("Unknown scenario");
      body.replaceChildren(renderWalkthrough(scenario, activation, contracts, item.id, initialStepId));
    } catch {
      body.replaceChildren(element("p", "No se pudo cargar el recorrido técnico. Cierra y vuelve a abrir para reintentar."));
      delete body.dataset.loaded;
    }
  });
  if (initialStepId) panel.open = true;
  return panel;
}

function render(item, initialStepId) {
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
  if (item.simulation.scenario_ref) example.append(renderTechnical(item, initialStepId));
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
    select.addEventListener("change", () => {
      status.textContent = "";
      render(model.cases.find(item => item.id === select.value));
      remember(select.value);
    });
    select.disabled = false;
    status.textContent = model.cases.length + " ejemplos disponibles.";
    const params = new URLSearchParams(location.search);
    const initial = model.cases.find(item => item.id === params.get("case")) || model.cases[0];
    select.value = initial.id;
    render(initial, initial.id === params.get("case") ? params.get("step") : null);
  } catch {
    status.textContent = "No se pudo cargar el catálogo. Recarga la página para volver a intentarlo.";
  }
}
load();
