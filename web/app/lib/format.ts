export function shortModel(name: string | null | undefined): string {
  if (!name) return "";
  const last = name.split("/").pop() ?? name;
  return last;
}

export function relativeDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const now = new Date();
  const days = Math.floor((startOfDay(now) - startOfDay(date)) / 86400000);
  if (days <= 0) return date.toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit" });
  if (days === 1) return "ayer";
  if (days < 7) return date.toLocaleDateString("es", { weekday: "long" });
  return date.toLocaleDateString("es", { day: "numeric", month: "short" });
}

function startOfDay(date: Date): number {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
}

const TOOL_LABELS: Record<string, string> = {
  list_notes: "Listando notas",
  read_note: "Leyendo nota",
  search_notes: "Buscando en las notas",
  note_links: "Revisando enlaces",
  write_note: "Escribiendo nota",
  append_note: "Añadiendo a una nota",
  replace_in_note: "Editando una nota",
  delete_note: "Borrando una nota",
  set_reminder: "Programando un recordatorio",
  list_reminders: "Consultando recordatorios",
  cancel_reminder: "Cancelando un recordatorio",
  load_skill: "Cargando skill",
  project_list: "Consultando proyectos",
  project_create: "Creando proyecto",
  project_log: "Anotando avance",
  project_update: "Actualizando proyecto",
  project_step: "Gestionando pasos",
  project_adopt: "Adoptando proyecto",
};

export function toolLabel(name: string): string {
  return TOOL_LABELS[name] ?? name.replace(/_/g, " ");
}

export function toolDetail(args: Record<string, unknown>): string {
  const value = args.name ?? args.query ?? args.path;
  return typeof value === "string" ? value : "";
}
