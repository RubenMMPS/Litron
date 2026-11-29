---
name: seguimiento-proyecto
description: Úsala cuando Rubén hable de uno de sus proyectos personales para crearlo, apuntar un avance, cambiar su estado o prioridad, añadir o completar un próximo paso, o preguntar cómo va.
---

# Seguimiento de proyectos personales

Los proyectos personales de Rubén se gestionan únicamente con estas herramientas. No uses write_note ni append_note para ellos: las herramientas ya guardan todo con el formato correcto y la fecha de hoy.

| Si Rubén quiere... | Usa |
| --- | --- |
| crear un proyecto nuevo | project_create |
| apuntar que hizo algo | project_log |
| cambiar estado, prioridad, stack, repositorio, objetivo o estado actual | project_update |
| añadir un paso pendiente | project_step con action add |
| marcar un paso como hecho | project_step con action done |
| saber cómo van sus proyectos | project_list |
| arreglar una nota de proyecto antigua | project_adopt |

## Valores permitidos

- Estado: `idea`, `en-curso`, `pausado`, `terminado`.
- Prioridad: `alta`, `media`, `baja`.
- El nombre del proyecto puede escribirse como lo diga Rubén (por ejemplo `LitroVegas` o `litro vegas`): se localiza igualmente.

## Cómo actuar

1. Identifica qué quiere Rubén y llama a la herramienta que corresponde, rellenando solo los datos que él dijo. No inventes objetivos, tecnologías ni pasos: lo que no sepas, no lo pongas.
2. Si una herramienta devuelve un error, léelo y corrígelo. Si dice que la nota no tiene el formato de seguimiento, llama a project_adopt con ese nombre y repite la acción original.
3. Si Rubén cuenta un avance que además cambia el estado o completa un paso, haz las dos cosas: project_log y después project_update o project_step.
4. Para saber cómo va un proyecto concreto, llama a project_list y responde solo con la línea de ese proyecto: estado, prioridad, última actualización, próximo paso y último avance.
5. Cuando termines, confirma en una frase qué hiciste.

## Reglas

- Solo proyectos personales. Si lo que menciona parece trabajo de una empresa, pregúntale antes de apuntarlo.
- project_adopt conserva todo el contenido de la nota y le pone estado `en-curso` y prioridad `media` por defecto. Díselo a Rubén para que lo corrija si no es así.
