import { Link } from "react-router";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

function linkNotes(text: string): string {
  return text.replace(/\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]/g, (_match, name: string) => {
    const clean = name.trim();
    const label = clean.split("/").pop() ?? clean;
    return `[${label}](/memoria?n=${encodeURIComponent(clean)})`;
  });
}

const components: Components = {
  p: ({ children }) => <p className="my-2 first:mt-0 last:mb-0">{children}</p>,
  ul: ({ children }) => <ul className="my-2 list-disc pl-5 first:mt-0 last:mb-0">{children}</ul>,
  ol: ({ children }) => <ol className="my-2 list-decimal pl-5 first:mt-0 last:mb-0">{children}</ol>,
  li: ({ children }) => <li className="my-0.5">{children}</li>,
  h1: ({ children }) => <h3 className="mb-1 mt-4 text-lg font-semibold first:mt-0">{children}</h3>,
  h2: ({ children }) => <h3 className="mb-1 mt-4 text-base font-semibold first:mt-0">{children}</h3>,
  h3: ({ children }) => <h4 className="mb-1 mt-3 font-semibold first:mt-0">{children}</h4>,
  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
  blockquote: ({ children }) => <blockquote className="my-2 border-l-2 border-accent pl-3 text-muted">{children}</blockquote>,
  hr: () => <hr className="my-3 border-line" />,
  code: ({ children, className }) => (
    <code className={`rounded-md bg-bg px-1.5 py-0.5 font-mono text-[0.875em] ${className ?? ""}`}>{children}</code>
  ),
  pre: ({ children }) => (
    <pre className="my-2 overflow-x-auto rounded-xl border border-line bg-bg p-3 font-mono text-sm first:mt-0 last:mb-0 [&_code]:bg-transparent [&_code]:p-0">
      {children}
    </pre>
  ),
  table: ({ children }) => (
    <div className="my-2 overflow-x-auto">
      <table className="w-full border-collapse text-sm">{children}</table>
    </div>
  ),
  th: ({ children }) => <th className="border border-line px-2.5 py-1 text-left font-semibold">{children}</th>,
  td: ({ children }) => <td className="border border-line px-2.5 py-1">{children}</td>,
  a({ href, children }) {
    if (href?.startsWith("/memoria")) {
      return (
        <Link className="rounded-md bg-accent-soft px-1 text-accent no-underline hover:underline" to={href} data-note-link>
          {children}
        </Link>
      );
    }
    return (
      <a className="text-accent underline underline-offset-2" href={href} target="_blank" rel="noreferrer noopener">
        {children}
      </a>
    );
  },
};

export function Markdown({ text }: { text: string }) {
  return (
    <div className="min-w-0">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {linkNotes(text)}
      </ReactMarkdown>
    </div>
  );
}
