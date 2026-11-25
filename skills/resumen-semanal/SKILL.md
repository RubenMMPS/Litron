---
name: resumen-semanal
description: Úsala cuando Rubén pida un repaso de sus proyectos personales, qué tiene pendiente, en qué debería trabajar, qué lleva tiempo sin tocar o un resumen de la semana.
---

# Resumen de proyectos

1. Usa list_notes y quédate con las notas cuyo nombre empieza por `proyectos/`.

2. Lee cada una con read_note. Si hay más de diez, empieza por las de estado `en-curso`. Ignora las `terminado`, salvo que Rubén las pida.

3. De cada proyecto extrae: estado, prioridad, fecha de `actualizado`, primer próximo paso sin marcar (`- [ ]`) y la última entrada del Registro.

4. Calcula cuántos días han pasado desde `actualizado` hasta la fecha actual de tu contexto.

5. Responde con este formato, en español y sin relleno:
   - **En curso:** una línea por proyecto con su próximo paso y los días desde la última actualización.
   - **Pausados:** solo el nombre y el motivo, si consta en la nota.
   - **Sin tocar hace más de 14 días:** los proyectos en curso que cumplan eso.
   - **Sugerencia:** en una frase, cuál conviene retomar primero según prioridad y antigüedad.

6. Si a un proyecto le falta `actualizado`, estado o el formato del seguimiento, indícalo al final en una línea para que Rubén decida si adaptar la nota.

7. No escribas ni modifiques ninguna nota. Al terminar, ofrece guardar el resumen como `resumenes/AAAA-MM-DD` y hazlo solo si Rubén lo acepta.
