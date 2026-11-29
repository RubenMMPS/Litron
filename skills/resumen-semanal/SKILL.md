---
name: resumen-semanal
description: Úsala cuando Rubén pida un repaso de sus proyectos personales, qué tiene pendiente, en qué debería trabajar, qué lleva tiempo sin tocar o un resumen de la semana.
---

# Resumen de proyectos

1. Llama una sola vez a project_list. Devuelve una línea por proyecto con su estado, prioridad, última actualización (con los días que han pasado), próximo paso y último avance. No hace falta leer ninguna nota por separado.

2. Con esa lista, responde en español y sin relleno con este formato:
   - **En curso:** una línea por proyecto con su próximo paso y los días desde la última actualización.
   - **Pausados:** solo el nombre.
   - **Ideas:** solo el nombre.
   - **Sin tocar hace más de 14 días:** los proyectos en curso que lo cumplan.
   - **Sugerencia:** en una frase, cuál conviene retomar primero según prioridad y antigüedad.

3. Incluye todos los proyectos de la lista. Ignora los `terminado`, salvo que Rubén los pida.

4. Si algún proyecto aparece como SIN FORMATO de seguimiento, dilo al final en una línea y ofrece adaptarlo con project_adopt. No lo adaptes sin que él lo acepte.

5. No modifiques ninguna nota.
