# GAICA: bloqueos y su salida (head b6dae3f, implementado, NO aceptado)

Sacado del código: todas las razones de bloqueo persistente de `approved_bundle`, `next_step`, `boundary`, `runtime_problem`, `discovery_catalogue` y `configure_tools`. Un test lee ese código y falla si aparece una razón sin clasificar.

| Tipo de bloqueo | Ejemplo | Salidas que ofrece `doctor` |
|---|---|---|
| Sin aprobar / aprobación no coincide | "require human approval" | approve (si está en aprobación), amend (si nada verificado), restart |
| Gobierno cambiado (política, motor, catálogo) | "policy/engine/catalog changed" | restaurar a mano, amend, back, restart |
| Evidencia/modo sellado distinto | "mode mismatch", "Sealed bundle changed" | amend, back, restart |
| Secuencia o recibos rotos | "Invalid execution sequence", "Missing or failed receipt" | amend, back, restart |
| Operación externa incierta | "Uncertain operation outcome" | revisar a mano, amend, back, restart |
| Efectos sin verificar | "Restore unverified side effects" | deshacer a mano, amend, back, restart |
| Fuera de alcance | "Out-of-scope changes: x" | reopen del paso, deshacer, amend, back, restart |
| Deriva en descubrimiento | "Files changed before approval" | restaurar a mano, amend, back, restart |
| Cualquier otro (desconocido) | texto nuevo | amend (si procede), back (si procede), restart |

Reglas: `restart` siempre aparece al final; hay exactamente una opción recomendada cuando hay bloqueo; `amend` solo si no hay pasos verificados (si los hay, `reopen`). Comprobación fallida repetida (no es bloqueo): doctor ofrece amend recomendado. Los rechazos del hook y los errores del comando apuntan a `doctor`.

No cubierto: errores de entrada de un comando (mal formato; el mensaje dice cómo corregirlo y se repite el comando); el límite de 5 recuperaciones por tarea lleva a restart con confirmación humana; el modo no interactivo (auto) no puede dar el clic: hay que cambiar a modo normal.
