# Plan de estabilización de ramas — 2026-12-23

> Análisis y plan **solo de lectura**: no se ha fusionado, borrado ni empujado nada a ramas existentes.
> Estado medido en vivo contra git/PRs/CI el 2026-12-23. `main` = `2f87291`.
> Rama de este documento: `claude/project-thread-v18sd0`. Marcado **[DECISIÓN VICTOR]** = necesita tu OK.

## 1. Resumen en una frase
Todo el trabajo de código vive en **una sola cadena** (`#29 → #30 → fix/gaica-plan-and-test-evidence`, 271 commits, 9 000 líneas). Solo choca con `main` en `HANDOFF.md`. El resto son documentos, ramas ya fusionadas (borrables) y 4 ramas históricas que hay que decidir.

## 2. Mapa gráfico

```mermaid
flowchart LR
  main["main 2f87291"]
  subgraph CODIGO["Cadena de código (una sola línea)"]
    p29["#29 feature/gdc-balanced-enforcement<br/>GDC (draft, conflicto HANDOFF)"]
    p30["#30 fix/gaica-testing-enforcement<br/>P0.1 evidencia de tests (draft, limpio)"]
    p42["#42 fix/gaica-plan-and-test-evidence<br/>dependencias del plan + evidencia distinta<br/>(base equivocada: 8dwnji)"]
    p29 --> p30 --> p42
  end
  p42 -.-> main
  p25["#25 fix/claude-project-root<br/>(launcher/raíz, conflicto trivial)"] -.-> main
  p36["#36 wmbyxb<br/>docs+diagramas (limpio, CI ok)"] --> main
  p43["#43 5x2n9t<br/>correcciones HANDOFF (CI casi ok)"] --> main
  obs["claude/unified-handoff<br/>solo HANDOFF obsoleto"]:::old
  h8["claude/project-thread-8dwnji<br/>base de #42, solo logs HANDOFF"]:::old
  classDef old fill:#eee,stroke:#999,color:#555
```

## 3. Tabla por rama (ramas con trabajo propio)

| Rama | PR | Propósito | Contenido único | CI (head) | Choque con main | Estado |
|---|---|---|---|---|---|---|
| `feature/gdc-balanced-enforcement` | #29 draft | GDC: despacho determinista acotado | 17 archivos, +2433 | verde | **HANDOFF.md** | Listo salvo conflicto; es la base de la cadena |
| `fix/gaica-testing-enforcement` | #30 draft (base=#29) | P0.1 evidencia real de tests | +5402/-201, 51 archivos (incluye #29) | verde | HANDOFF.md | Contenida en #42 |
| `fix/gaica-plan-and-test-evidence` | #42 (base=`8dwnji`, **mal**) | Plan completo + no reutilizar evidencia (#35, #40) | +295/-30 sobre #30; incluye #29 y #30 | verde | HANDOFF.md | **Cabeza de la cadena; la que hay que integrar** |
| `claude/unified-handoff` | — | HANDOFF unificado antiguo | mismo código que #42; solo difiere HANDOFF.md (−23 líneas) | — | HANDOFF.md | Obsoleta (main manda) |
| `claude/project-thread-8dwnji` | base de #42 | Historial HANDOFF de Claude | 267 commits, casi todo HANDOFF + código ya duplicado en #42 | — | HANDOFF.md | Obsoleta tras integrar #42 |
| `fix/claude-project-root` | #25 | Reconocer raíz instalada + lanzador | 4 archivos, +53/-9 | verde | `CLAUDE.integration.md` (trivial) | Independiente; rebase y fusionar |
| `claude/project-thread-wmbyxb` | #36 | Notas, diagramas, P3-P5 | 135 archivos solo docs | verde | ninguno | Fusionable ya |
| `claude/project-thread-5x2n9t` | #43 | Correcciones de HANDOFF | 1 archivo | 1 check en curso | ninguno | Fusionar al terminar CI |
| `docs/claude-knowledge-transfer` | — | Paquete KT (traspaso) | 24 archivos de docs | — | ninguno | **Conservar** (traspaso 12-23) |
| `docs/gaica-alternatives-v1-5` | — | Investigación v1.5 de ChatGPT (SVG) | 36 archivos | — | ninguno | Conservar; la escribe ChatGPT |
| `feature/gve-trusted-snapshot` | — | `trusted_snapshot.py` + tests | 8 archivos, parte antigua de main | — | HANDOFF.md | **[DECISIÓN VICTOR]** ¿rescatar o archivar? Nunca tuvo PR |
| `feature/gcr-sqlite-index` | — | Evidencia de prueba GCR | 38 archivos: sqlite, trazas 1 MB, `.hms-state` | — | ninguno | **No fusionar** (artefactos). Archivar con tag |
| `refactor/repository-architecture` | — | 2 commits de HANDOFF antiguos | 1 archivo | — | HANDOFF.md | Histórica: archivar |

## 4. Ramas ya integradas o vacías (candidatas a borrar, tras tu OK)
- **Contenidas en main (0 commits propios):** `design-systems`, `gaica-trial-efficiency`, `gde-atlas-parity`, `gde-case-use-examples`, `gde-flow-fidelity`, `gde-label-placement`, `gex-complete-cases`, `gex-contract-evidence`, `gex-step-activation`, `gex-technical-cases`, `guided-explorer`, `independent-evidence`, `independent-inventory`, `pages-verification`, `portable-collectors`, `ui-ux-atlas`, `verification-quality` (todas `feature/…`) y `fix/gaica-reliability-usability` (#27).
- **Fusionadas por squash (parches distintos pero contenido ya en main):** `feature/gcr-lite` (#22), `feature/claude-launcher` (#24, idéntico a main), `docs/gcr-proposal-svg` (#20). Verificado por diff de archivos: `claude-launcher` 0 diferencias; `gcr-lite` 9 de 33 y `gcr-proposal-svg` 3 de 22 difieren porque main las evolucionó después.
- Antes de borrar: crear tag `archive/<nombre>` en cada una (recuperable al instante).

## 5. Orden de integración recomendado
1. **#43** (HANDOFF, solo docs) cuando termine su check pendiente. Riesgo: ninguno.
2. **#36** (docs/diagramas, verde, sin choques). Riesgo: bajo (135 archivos, solo docs).
3. **Cadena de código.** Recomendada: integrar `fix/gaica-plan-and-test-evidence` a `main` (en un PR nuevo, o reorientando #42 a main) tras resolver **HANDOFF.md tomando la versión de main** (único archivo en conflicto, comprobado con `git merge-tree`). Cierra #29 y #30 como «incluidas» (sus commits ya están dentro). Riesgo: medio, cambio grande (+9 000); mitigación: CI exacto en el head de integración + `python -m unittest discover -s tests`. Alternativa más lenta: #29 → #30 → #42 uno a uno (3 resoluciones de HANDOFF). **[DECISIÓN VICTOR]**
4. **#25** (rebase sobre main; conflicto trivial en `CLAUDE.integration.md`: una línea en blanco). Riesgo: bajo. Hacerlo después de 3 para que sus tests corran sobre el estado final.
5. **Limpieza** (sección 4 y archivados) solo con tu aprobación, con tags previos.
6. HANDOFF de main: una entrada con rama/SHA de cada paso (reglas del proyecto).

## 6. Pasos concretos (no ejecutados)
1. `git fetch`; comprobar cabezas remotas y que ChatGPT no ha escrito (regla de una sola mano por rama).
2. Fusionar #43 y #36 (squash o merge, como prefieras).
3. Crear rama `integration/p0-gdc-testing-plan` desde `main`; `git merge origin/fix/gaica-plan-and-test-evidence`; resolver HANDOFF con `git checkout --ours HANDOFF.md`; ejecutar tests; abrir PR a `main`.
4. Con CI verde y tu OK: fusionar; cerrar #29/#30/#42 con comentario que enlaza el PR de integración.
5. Rebase de `fix/claude-project-root` sobre main; CI; fusionar #25.
6. Tags `archive/*` y borrado de ramas de la sección 4; archivar `unified-handoff`, `8dwnji`, `wmbyxb`, `5x2n9t` cuando sus PR estén fusionados.

## 7. Decisiones que necesita Victor
1. ¿Una sola integración (recomendada) o #29 → #30 → #42 por separado?
2. `feature/gve-trusted-snapshot`: ¿rescatar (rebase + PR) o archivar con tag?
3. ¿Borrar tras tag las ~21 ramas ya integradas y las históricas (`unified-handoff`, `refactor/repository-architecture`, `gcr-sqlite-index`)?
4. `docs/claude-knowledge-transfer`: ¿llevarla a main antes del traspaso del 23-12?

## 8. Comprobaciones hechas
- PRs, mergeability y CI: API de GitHub en vivo (head de cada PR).
- Conflictos: `git merge-tree --write-tree` de cada rama contra `main`.
- Ancestría: `git merge-base --is-ancestor` (#29 ⊂ #30 ⊂ #42 ⊂ unified-handoff). `unified-handoff` vs #42: solo HANDOFF.md.
- **Tests de la integración propuesta (simulada en local, sin push):** `main` 2f87291 + `fix/gaica-plan-and-test-evidence` (7a73d6f), HANDOFF.md de main: `python3 -m unittest discover -s tests` → **445 tests OK** (312 s). No sustituye al CI exacto del PR de integración.
