---
name: seguimiento-proyecto
description: Úsala cuando Rubén hable de uno de sus proyectos personales para crearlo, apuntar un avance, cambiar su estado o prioridad, añadir o completar un próximo paso, o preguntar cómo va.
---

# Seguimiento de proyectos personales

Cada proyecto es una nota en `proyectos/<nombre>`. Solo se registran proyectos personales de Rubén.

## Formato de la nota

```
---
estado: en-curso
prioridad: media
stack: Vue 3, Pinia
repo:
actualizado: AAAA-MM-DD
---
# Nombre del proyecto

## Objetivo
Una o dos frases.

## Estado actual
Dónde está ahora mismo.

## Próximos pasos
- [ ] Primer paso
- [ ] Segundo paso

## Registro
- AAAA-MM-DD: qué se hizo
```

Valores permitidos: estado `idea`, `en-curso`, `pausado` o `terminado`; prioridad `alta`, `media` o `baja`.

La sección Registro va siempre la última, porque los avances nuevos se añaden al final del archivo.

## Pasos

1. Localiza el proyecto: usa list_notes y busca entre las notas que empiezan por `proyectos/`. Si existe, léela con read_note y usa su nombre actual. No crees una segunda nota del mismo proyecto.

2. Si el proyecto no existe, créalo con write_note en `proyectos/<nombre>`, con el nombre en minúsculas y guiones. Rellena solo lo que Rubén haya dicho y deja vacío lo demás: no inventes objetivos, tecnologías ni pasos. Después añade una línea a la nota `index` con append_note: `- [[proyectos/<nombre>]]: descripción de pocas palabras`.

3. Para apuntar un avance, usa append_note sobre la nota del proyecto con una línea `- AAAA-MM-DD: lo que se hizo`, con la fecha actual de tu contexto. Si el avance cambia el estado, completa un paso o añade uno nuevo, aplica además el paso siguiente.

4. Para cambiar estado, prioridad, stack, repo, objetivo, estado actual o próximos pasos: lee la nota con read_note y reescríbela con write_note enviando el contenido completo. Cambia únicamente lo que Rubén pidió, copia todo lo demás exactamente igual (incluido el Registro entero) y pon en `actualizado` la fecha de hoy. Un paso completado se marca con `- [x]`; nunca lo borres.

5. Si la nota existente no sigue este formato (por ejemplo, una nota escrita antes de esta skill), no la reescribas sin avisar. Explica en una frase qué vas a cambiar, conserva todo el contenido original adaptándolo (lo que no encaje va en Estado actual) y espera la confirmación de Rubén antes de usar write_note.

6. Para consultar cómo va un proyecto, léelo y responde con: estado, prioridad, primer próximo paso sin marcar y la última entrada del Registro.

## Reglas

- No inventes datos. Si falta algo, pregunta o déjalo vacío.
- No borres entradas del Registro ni pasos completados.
- Las fechas siempre en formato AAAA-MM-DD.
- Si Rubén menciona un proyecto que parece de trabajo y no personal, pregúntale antes de apuntarlo.
