import { Link } from "react-router";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

function linkNotes(text: string): string {
  return text.replace(/\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]/g, (_match, name: string) => {
    const clean = name.trim();
    const label = clean.split("/").pop() ?? clean;
    return `[${label}](/memoria?n=${encodeURIComponent(clean)})`;
  });
}

export function Markdown({ text }: { text: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a({ href, children }) {
            if (href?.startsWith("/memoria")) {
              return (
                <Link className="note-link" to={href}>
                  {children}
                </Link>
              );
            }
            return (
              <a href={href} target="_blank" rel="noreferrer noopener">
                {children}
              </a>
            );
          },
        }}
      >
        {linkNotes(text)}
      </ReactMarkdown>
    </div>
  );
}
