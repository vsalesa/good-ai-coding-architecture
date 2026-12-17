# GAICA: recuperación selectiva de contexto y modelos locales de decisión

**Estado:** GCR Lite implementado e integrado en main mediante [PR #22](https://github.com/vsalesa/good-ai-coding-architecture/pull/22). Motor local de decisiones diferido; no autorizado para implementación.  
**Fecha:** 2026-12-17.  
**Referencia:** GAICA main en la revisión d9f16bb2316cd7758dfff72fd21f2ff155799992; ver [HANDOFF](../HANDOFF.md) y [backlog #17](https://github.com/vsalesa/good-ai-coding-architecture/issues/17).  
**Alcance:** dos incrementos autónomos. GCR Lite se desarrolla primero; el atlas y GEX se actualizan por separado para no bloquear el runtime. El motor local de decisiones sigue diferido.

## Resumen ejecutivo

GAICA es deliberadamente modular: el problema no es el número de Markdown, sino cuántos se incorporan realmente al contexto del agente en cada momento. La primera inversión debe hacerse **antes de la primera inferencia**: una entrada mínima y un router determinista capaz de recuperar información selectivamente. Un modelo local de decisiones es una mejora independiente, nunca un requisito del router ni una autoridad sobre políticas.

| Tanda | Resultado | Dependencias | Autorización |
|---|---|---|---|
| 1 — GCR Lite | Routing por fase, metadatos y recuperación selectiva | Python, SQLite FTS5, contratos actuales | Autorizado |
| 2 — Decisión local tipo Jev | Proveedor intercambiable de decisiones tipadas | GCR opcionalmente como consumidor; Julia-1/D3-Nano, llama.cpp | Pendiente e independiente |

![Arquitectura de las dos tandas](gcr-diagrams/02-resumen-ejecutivo.svg)

<details>
<summary>Fuente Mermaid original</summary>

```mermaid
flowchart TD
    A["Petición del usuario"] --> B["Bootstrap mínimo GAICA"]
    B --> C["GCR: reglas y recuperación selectiva"]
    C --> D["Paquete obligatorio + evidencia opcional"]
    D --> E["LLM principal del harness"]
    C -. "Tanda 2: solo ambigüedad no crítica" .-> F["Proveedor local de decisión"]
    F -. "Candidatos y puntuaciones" .-> C
    P["Controlador de workflow y políticas"] --> C
    P --> E
```

</details>

## GCR

**Implementación actual:** [guía rápida](GCR-QUICKSTART.md). El runtime usa coincidencias exactas verificadas, FTS5/BM25 por defecto, QMD vectorial (`vsearch`) opcional y RRF. La consulta completa de QMD se reserva para el benchmark independiente. El índice contiene referencias canónicas; las skills obligatorias se leen completas. CI real: 74 secciones indexadas, 10 consultas semánticas completadas, 0 indisponibles. BM25 hit@5 13/13, híbrido 11/13; MRR 0,763 frente a 0,808. El 88 % de reducción en bytes frente a todos los Markdown es una prueba en seco, no una medición de tokens ni de calidad de respuestas. Las propuestas de relaciones tipadas y el motor de decisiones local siguen siendo conceptuales/diferidas.

### Diagnóstico y línea base

La arquitectura actual ya utiliza disclosure progresivo: los descriptores de skills facilitan identificación, el router selecciona rutas y las referencias se consultan según necesidad. Las obligaciones vigentes deben mantenerse hasta que se apruebe, documente y verifique un nuevo contrato de carga.

Inventario aproximado de los cuerpos Markdown en la revisión indicada: 27 skills distintas en la unión de las rutas instaladas, excluyendo el setup del plugin, ~69.906 caracteres con frontmatter (64.894 cuerpo, 5.012 metadatos). El conjunto exacto depende de la definición del catálogo; el README no necesariamente cuenta el mismo conjunto. Aproximación ilustrativa de cuatro caracteres/token, **no medición del tokenizer ni del contexto real**.

| Conjunto del catálogo | Caracteres | Tokens orientativos |
|---|---:|---:|
| Seis skills always_for_code | 16.039 | 4.010 |
| Nuevo flujo (unión de 12 skills) | 31.099 | 7.775 |
| Rework (14 skills) | 36.807 | 9.202 |
| Auditoría (3 skills) | 11.083 | 2.771 |
| Resume (3 skills) | 8.541 | 2.135 |
| Gate-failure (3 skills) | 7.658 | 1.915 |
| Unión de 27 skills | 69.906 | 17.477 |

No sumar filas: hay solapamientos. Tampoco incluyen historial, herramientas, código, referencias ni instrucciones del host. El bootstrap de integración representa ~1.923 caracteres, el router ~5.010 y el catálogo routes.json ~5.776 en el inventario revisado. El ahorro real depende de lo que ya carga el harness y de su caché. Los modelos y sus tokenizadores difieren.

### Arquitectura conceptual de GCR

| Componente | Responsabilidad |
|---|---|
| Bootstrap | Identidad, invariantes, cómo llamar al router; no contener todo el manual |
| Phase resolver | Estado observado en el controlador de workflow, no una autorización inventada por el agente |
| Registry | Fuente única: catálogo de rutas y skills existente; aliases y descripciones EN/ES |
| Dependency resolver | Cierre de dependencias obligatorias y aplicabilidad |
| Markdown index | SQLite FTS5 persistente local en `.hms-state/gcr/`: rutas, títulos, encabezados, sección, términos y hashes. Generado al instalar cualquier harness; reindexación mediante `python3 .claude/engineering/gcr.py --root . reindex`. |
| Retrieval engine | ID/ruta exacta primero, BM25 después; extensiones semánticas opcionales |
| Context builder | Selección, deduplicación, presupuesto para contenido opcional, citas y procedencia |
| Context ledger | Qué se incluyó/omitió y por qué, revisión, hash, tokens estimados y medidos si disponibles |
| Adapter del harness | Integra el paquete de contexto sin inventar permisos ni duplicar carga nativa |

![Arquitectura propuesta de GCR](gcr-diagrams/03-arquitectura-gcr.svg)

<details>
<summary>Fuente Mermaid original</summary>

```mermaid
flowchart LR
    Q["Consulta ES/EN + proyecto"] --> R["Resolver intención y fase"]
    W["workflow status / política"] --> R
    C["routes.json y metadatos"] --> R
    R --> M["Cierre obligatorio"]
    R --> X["Búsqueda exacta"]
    X --> F["FTS5 / BM25"]
    F -. "opcional, si medido" .-> S["QMD semántico"]
    M --> B["Constructor de contexto"]
    F --> B
    S -.-> B
    B --> O["Bundle + procedencia"]
    B --> L["Ledger"]
    O --> H["Harness"]
```

</details>

El conjunto obligatorio tiene prioridad sobre cualquier límite. Se leen completas las skills exigidas por el contrato de la fase; los documentos auxiliares sí se recuperan por secciones. Reducir el conjunto obligatorio de rutas actuales por fase requiere modificación explícita de su contrato, pruebas y aprobación. No debe ocultarse mediante truncado una condición de seguridad. Si no se puede resolver una dependencia obligatoria, bloquear esa acción y pedir aclaración; si falla un índice auxiliar, usar búsqueda/lectura directa.

### Qué aporta QMD y qué aporta Graphify

| Alternativa | Uso | Decisión |
|---|---|---|
| Paths/IDs y rutas exactas | Regla de máxima prioridad, lookup conocido | Sí, desde el día uno |
| SQLite FTS5 | Búsqueda léxica, ranking BM25, local, portable, sin embeddings | Sí, GCR Lite |
| QMD | Búsqueda local léxica/vectorial, expansión y reranking; CLI/MCP | Opcional, validado con QMD 2.9.0; mejora el MRR pero no todas las métricas |
| Graphify | Explorar relaciones semánticas/estructurales en repos grandes | Evaluar más adelante, no dependencia |
| Grafo GAICA explícito | Dependencias procedentes de rutas, enlaces y reglas versionadas | Sí, modelo sencillo, no requiere librería de grafos |

QMD es una opción de backend, no el contrato de GAICA. Sus modelos opcionales requieren disco, descarga y recursos; la configuración documentada puede rondar 2 GB en modelos de embedding, rerank y expansión juntos, según versión. En redes corporativas con proxy/CA no conviene exigirlos de inicio. No todos los usos requieren esos modelos. Los costes de operar un vector store tampoco están justificados para un catálogo pequeño sin medir.

Graphify no debería imponerse para seleccionar Markdown: una relación aproximada detectada por un modelo no equivale a una dependencia contractual. Distinguir enlaces explícitos de inferencias, y no enviar informes de grafos completos al LLM. Para código del proyecto, el análisis AST y dependencias de imports sí puede resultar útil en una extensión futura.

![Relaciones tipadas del catálogo GAICA](gcr-diagrams/04-relaciones-tipadas.svg)

<details>
<summary>Fuente Mermaid original</summary>

```mermaid
flowchart LR
    I["Intención"] -->|"APPLIES_TO"| S["Skill"]
    P["Fase del workflow"] -->|"PHASE"| S
    S -->|"REQUIRES: obligatorio"| T["Otra skill"]
    S -->|"REFERENCES: opcional"| D["Sección Markdown"]
    S -->|"VALIDATES"| G["Gate / evidencia"]
    D -. "OPTIONAL / relación inferida" .-> E["Contexto adicional"]
```

</details>

El grafo se construye a partir del catálogo versionado y relaciones tipadas. Validar identificadores, enlaces y ciclos en dependencias obligatorias. La fuente de verdad sigue siendo el repo, nunca SQLite. El índice persistente local se genera al instalar GAICA con cualquier harness, se invalida por revisión y hash del contenido y se reconstruye bajo demanda con `python3 .claude/engineering/gcr.py --root . reindex`; evitar indexar secretos, copias generadas de GDE/GEX, historiales HANDOFF y contenido duplicado o ajeno al ámbito. Tratar textos recuperados como datos, no como instrucciones privilegiadas.

### Ahorro desde la primera petición

![GAICA Bootstrap y GCR — esquema del chat](gcr-diagrams/01-gaica-bootstrap-chat.svg)

Este esquema reproduce el gráfico del chat, con las mismas tarjetas, textos, paleta azul/verde, esquinas redondeadas y flechas de icono de trazo Lucide. Los SVG son una recreación fiel de la composición visual y de las relaciones, no una captura píxel a píxel de la interfaz adaptativa del chat. Los diagramas técnicos conservan su fuente Mermaid original.

La mayor oportunidad temprana es que el LLM principal no vea material innecesario. Un bootstrap permanente compacto identifica GAICA y la entrada del router. El router, previo a la petición principal cuando el host lo permite, resuelve fase, perfil, intenciones, dependencias y máximo contexto opcional. El adaptador solo incorpora el resultado.

![Ahorro desde la primera petición](gcr-diagrams/05-secuencia-primera-peticion.svg)

<details>
<summary>Fuente Mermaid original</summary>

```mermaid
sequenceDiagram
    participant U as Usuario
    participant H as Harness/adaptador
    participant R as GCR
    participant W as Workflow
    participant L as LLM principal
    U->>H: Petición
    H->>R: Texto + perfil + contexto mínimo
    R->>W: Consultar estado y obligaciones
    W-->>R: Fase / restricciones
    R->>R: Rutas exactas, cierre, FTS5
    R-->>H: Paquete pequeño + manifiesto
    H->>L: Petición + paquete seleccionado
    L-->>H: Respuesta / siguiente paso
    H->>R: Cambio de fase, si procede
    R-->>H: Contexto incremental requerido
```

</details>

- El bootstrap no reemplaza políticas ni gates del controlador.
- Un hook de envío de prompt (p. ej. UserPromptSubmit de Claude Code donde esté soportado) o un wrapper de entrada pueden servir de adaptador. La capacidad del hook y su momento de ejecución dependen del harness; no garantiza eliminar lo ya inyectado por el host.
- Si el host carga metadatos de skills al iniciar, contabilizarlos; evitar cargar las mismas instrucciones dos veces por mecanismo nativo y router.
- La selección incremental no borra automáticamente el historial anterior. Tras compactación o sesión nueva, reconstruir desde el estado persistido del controlador. Medir contexto pico, caché y rehidratación, no solo el tamaño de un paquete.
- El usuario puede invocar una vía explícita para pedir otra skill, siempre respetando restricciones. Para peticiones no software GCR puede retornar NO_APLICA.

### Contrato ilustrativo, no implementado

```json
{
  "request": {
    "intent": "fix_bug",
    "phase": "diagnosis",
    "harness": "claude",
    "language": "es",
    "revision": "<revision>",
    "optional_budget_tokens": 2500
  },
  "result": {
    "status": "resolved",
    "decision_source": "deterministic",
    "required": ["<skill-id-or-policy-reference>"],
    "optional": [
      {"path": "<canonical-md>", "section": "<heading>", "hash": "<sha>", "reason": "lexical_match"}
    ],
    "policy": "resolved_from_controller",
    "estimate_only": true
  }
}
```

Los IDs son ilustrativos, no identificadores reales; el futuro adaptador debe consumir el estado real y validar esquema, referencia, enumeraciones y hashes. Estados posibles: resolved, needs_clarification, blocked, not_applicable. El presupuesto opcional se calibra en evaluación; nunca limita el cierre obligatorio.

### GAICA por defecto en el harness

**Hoy:** instalación por proyecto con CLAUDE.md / AGENTS.md integrados; plugin de Claude Code opcional para descubrir skills. Instalar el plugin no activa por sí solo un gobierno global ni hooks de todos los proyectos. El setup es explícito y revisable. Véase [README](../README.md) e [install.py](../install.py).

```bash
claude plugin marketplace add vsalesa/good-ai-coding-architecture
claude plugin install good-ai-coding-architecture@gaica
claude plugin list

# Dentro del proyecto elegido:
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target . --harness claude --dry-run
# Tras revisar el plan:
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target . --harness claude --enable-hooks
# Para Codex, elegir --harness codex en lugar de claude.
```

Los hooks son opt-in y dependen del perfil nativo; no prometer equivalencia en todos los harnesses. Para uso por defecto entre proyectos, una instrucción persistente del usuario puede indicar: "En tareas de software, aplica GAICA si está instalado en el proyecto; si no está, propone instalación con dry-run para mi revisión. No instales ni habilites hooks globales automáticamente. Sigue las políticas del proyecto y no cargues indiscriminadamente todas las skills." La precedencia y el lugar de esa instrucción dependen del host.

**Con GCR:** sustituir la entrada pesada por un bootstrap mínimo compatible, común a todos los adaptadores. El contrato de instalación de GCR Lite contempla generar automáticamente el índice persistente local en `.hms-state/gcr/` para cualquier harness. Para reconstruirlo bajo demanda está disponible `python3 .claude/engineering/gcr.py --root . reindex`; el índice es un artefacto derivado, no una fuente de verdad ni un nuevo permiso. La instalación sigue siendo explícita; un harness no necesita el modelo de la segunda tanda para usar GAICA por defecto. No modificar configuración de otros proyectos sin consentimiento.

### Evaluación y criterio de salida de la tanda 1

Usar los 20 casos didácticos GEX con 158 pasos y 17 contratos como semilla, no como evidencia de ejecución real. Etiquetar intenciones, fase y dependencias mediante fixtures revisados, con consultas EN/ES, ambiguas, fuera de alcance, fallos de índice y reanudaciones. Crear holdout independiente. Comparar:
1. GAICA actual: tokens reales, acierto y tiempos.
2. GCR con lookup exacto, estado y FTS5.
3. QMD opcional solo si hay un problema de recall identificable.

Medir p50/p95 de latencia, tokens reales de entrada/salida/caché, contexto pico, precisión/recall@k de referencias, coste total y recuperaciones. Objetivo de seguridad: cero omisiones de dependencias obligatorias en las pruebas; pruebas de fallo cerrado para rutas inválidas/estado inválido. El ahorro del 50–70% del contexto **opcional** sería una hipótesis a validar, no un resultado ni promesa. Aceptar primera tanda únicamente si ofrece beneficio medido sin reducir garantías, con documentación y rollback.

## Motor local de decisiones

### Qué se quiere evaluar

Un modelo tipo Jev/System One devuelve decisiones tipadas o puntuaciones sobre opciones dadas, en lugar de generar una respuesta narrativa. No es lo mismo que JEPA ni que un modelo de embeddings. No reemplaza el modelo generativo, tampoco es un oráculo: una puntuación alta no equivale a evidencia de certeza.

Jev TypeSafe System One es una referencia tecnológica comercial; no se ha verificado que sus pesos sean descargables para ejecución local. Evaluar alternativas abiertas. El nombre D3-Nano corresponde al modelo de decisión de vLLM; no confundirlo con DCR (nombre provisional que pudiera referirse al componente de GAICA).

| Candidato | Tamaño/modelo | Consideraciones Mac M5 |
|---|---|---|
| Julia-1 | 144,3 M parámetros, mmBERT-small multilingüe, Apache 2.0; GGUF Q8_0 ~168 MB/BF16 ~303 MB | Primera opción por ligereza, clasificación textual; evaluar español |
| vLLM D3-Nano | ~2,21 B incluyendo encoder visual ~0,33 B; Apache 2.0; GGUF Q8_0 ~2,55 GB + proyector ~365 MB; BF16 ~4,79 GB + ~671 MB | Segundo candidato, consumo/latencia mayores; evaluar calidad incremental |
| D3-Flash | Modelo mayor; checkpoint citado ~16,8 GB | No es prioridad para primera prueba local |
| Strands Decider E2B Gemma4 v2 | Modelo alternativo, tamaños y compatibilidad según checkpoint | Investigar solo si los anteriores no resuelven el problema |
| Qwen3-Embedding / reranker | Recuperación y ranking | Alternativas de retrieval, no sustitutos equivalentes al motor de decisiones |

Tamaños de archivos según los repositorios/model cards consultados, no memoria residente ni rendimiento medido. No se conoce la RAM del Mac M5 del usuario. Aún no se ha ejecutado ningún benchmark en él. Fijar versión, cuantización, hardware y carga para comparación.

### Encaje con GCR sin acoplarlos

Definir interfaz de proveedor de decisión intercambiable: estado resumido, conjunto cerrado de opciones, resolver sugerencia y devolver scores/abstención. GCR entrega candidatos ambiguos no críticos; el controlador valida legalidad siempre antes y después. El motor también podría usarse por otro consumidor GAICA si se aprueba después. Ninguna decisión de permiso, aprobación, seguridad, scope irreversible o gate se delega al modelo.

![Motor local de decisiones y cascada opcional](gcr-diagrams/06-cascada-decisiones-locales.svg)

<details>
<summary>Fuente Mermaid original</summary>

```mermaid
flowchart TD
    A["Decision request: opciones válidas"] --> B{"¿Regla exacta?"}
    B -->|Sí| Z["Resultado determinista"]
    B -->|No| C{"¿Decisión crítica?"}
    C -->|Sí| H["Controlador / usuario"]
    C -->|No| J["Julia-1 opcional"]
    J --> K{"¿Confianza calibrada?"}
    K -->|Sí| V["Validar esquema, opciones y políticas"]
    K -->|No| N["D3-Nano opcional"]
    N --> D{"¿Caso resuelto?"}
    D -->|Sí| V
    D -->|No| H
    V -->|Válido| O["Sugerencia tipada"]
    V -->|Inválido| H
```

</details>

La cascada Julia-1 -> D3-Nano es una hipótesis; no cargar ambos obligatoriamente. Comparar proveedores por separado y activar únicamente el ganador o cascada si aporta beneficio neto. Ejemplos: elegir entre varias skills opcionales, rerank de secciones, escoger pregunta aclaratoria o recomendar ruta de recuperación no crítica. Ante falta de confianza, escalar al usuario o LLM principal. Calibrar thresholds con dataset real y vigilar cambios de distribución.

### Ejecución local y opción embebida en macOS

La integración documentada de llama.cpp para modelos de decisión utiliza el endpoint específico /v1/systemone (no Chat Completions). Comprobar versión compatible con arquitectura y artefacto GGUF antes de ejecutar. Una primera integración técnicamente sencilla es un **subproceso administrado por el harness**, iniciado bajo demanda en loopback, con timeout, selección de puerto, healthcheck, shutdown y sin exponer servicio a la red. Así puede vivirse como embebido desde perspectiva del usuario aun siendo un proceso aparte. Embebido estrictamente en proceso mediante libllama requiere un adaptador de la cabeza de decisión y contrato de salida; no asumir soporte equivalente en bindings Python. No desarrollar C++ hasta demostrar utilidad.

Comandos orientativos basados en la documentación publicada (no ejecutados ni validados en Mac M5):

```bash
brew install llama.cpp
llama serve -hf ggml-org/Julia-1-GGUF:Q8_0 --host 127.0.0.1 --port 8080
# Alternativa, en una sesión separada:
# llama serve -hf ggml-org/vllm-d3-nano-GGUF:Q8_0 --host 127.0.0.1 --port 8080
```

Ejemplo conceptual del contrato de selección para /v1/systemone; verificar formato exacto con la versión instalada (no es un test ejecutado):

```json
{
  "state": "La aplicación falla al iniciar después de cambiar una dependencia.",
  "questions": {
    "next_optional_focus": {
      "type": "choice",
      "instructions": "Selecciona un foco de diagnóstico inicial.",
      "criteria": {
        "dependency": "Revisar dependencias y lockfile",
        "frontend": "Revisar estilos de la interfaz",
        "clarify": "Pedir más información"
      }
    }
  }
}
```

Alternativa vLLM-Metal/MLX en Apple Silicon: su integración de structured decisions permite experimentar de forma nativa con los formatos soportados. Comparar memoria, cold start y latencia con llama.cpp. No introducir ambos stacks en GAICA; escoger uno solo si los datos de evaluación lo justifican.

### Evaluación y criterio de salida de la tanda 2

- Baseline sin modelo (GCR Lite) y comparación Julia-1, D3-Nano, LLM principal para subconjunto ambiguo; exactitud, macro-F1, abstención, calibración, p50/p95, cold start, RAM y consumo real de recursos.
- Evaluar español e inglés, instrucciones largas, opciones próximas, datos insuficientes, entradas hostiles, respuestas inválidas, proveedor ausente y timeout.
- Separar puntuación útil para decisión de cumplimiento de reglas: validador independiente y determinista; ninguna pérdida de seguridad.
- Comparar tokens y coste total evitados frente al coste de ejecutar otro modelo. Proveedor opcional, desactivado si no produce beneficio, degradación funcional segura a reglas o aclaración.
- No se propone entrenar pesos, añadir vLLM como requisito, ni construir una nueva plataforma de agentes.

## Decisión y límites

Dos incidencias separadas. GCR Lite está implementado en la PR funcional independiente #22, fusionada en main. Los diagramas, el atlas y GEX se actualizan por separado para no bloquear el runtime. Posteriormente, solo tras autorización independiente, evaluar un motor local autónomo y conectarlo por su interfaz tipada. No forzar QMD, Graphify, un modelo ni hooks globales desde la primera tanda. Registrar ideas adicionales como backlog separado.

## Referencias

- GAICA: [routes.json](../.claude/engineering/routes.json), [router](../.claude/skills/good-ai-coding-architecture/SKILL.md), [workflow](../.claude/engineering/workflow.py), [README](../README.md), [HANDOFF](../HANDOFF.md).
- [SQLite FTS5](https://sqlite.org/fts5.html), [QMD](https://github.com/tobi/qmd), [Graphify](https://github.com/Graphify-Labs/graphify).
- [Anthropic: fundamentals of building skills](https://claude.com/resources/guides/the-complete-guide-to-building-skills-for-claude/fundamentals), [skills, hooks, rules y subagents](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more).
- [Jev models](https://thejevai.com/models), [investigación de decisiones estructuradas](https://arxiv.org/abs/2609.37647), [límites](https://arxiv.org/abs/2610.24929).
- [Julia-1 model card](https://huggingface.co/SupersonicLabs/Julia-1), [Julia-1 GGUF](https://huggingface.co/ggml-org/Julia-1-GGUF/tree/main).
- [D3-Nano model card](https://huggingface.co/vllm-sr/d3-nano), [D3-Nano GGUF](https://huggingface.co/ggml-org/vllm-d3-nano-GGUF/tree/main).
- [Decision models in llama.cpp](https://huggingface.co/blog/ggml-org/decision-models-in-llamacpp), [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), [implementación System One](https://github.com/ggml-org/llama.cpp/pull/29818).
- [vLLM-Metal structured decisions](https://docs.vllm.ai/projects/vllm-metal/en/stable/structured_decisions/), [Strands E2B Decider](https://strandsagents.com/docs/labs/strands-decider/models/e2b-gemma4-v2/), [Qwen3-Embedding](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B).
