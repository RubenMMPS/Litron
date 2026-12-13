export function Mark({ size = "lg" }: { size?: "sm" | "lg" }) {
  const dimensions = size === "lg" ? "size-14 rounded-2xl text-3xl shadow-[0_0_40px_var(--color-accent-soft)]" : "size-8 rounded-lg text-base";
  return (
    <span
      className={`grid shrink-0 place-items-center border border-accent bg-accent-soft font-bold text-accent ${dimensions}`}
      aria-hidden="true"
    >
      L
    </span>
  );
}
