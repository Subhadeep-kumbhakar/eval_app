import katex from 'katex';
import 'katex/dist/katex.min.css';

export default function MathText({ text, className = '' }) {
  if (!text) return null;

  // Split text by LaTeX delimiters:
  // $$...$$ (block math)
  // $...$ (inline math)
  // \[...\] (block math)
  // \(...\) (inline math)
  const regex = /(\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]|\$[^$\n]+?\$|\\\([\s\S]*?\\\))/g;

  const parts = [];
  let lastIdx = 0;
  let match;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIdx) {
      parts.push({ type: 'text', content: text.slice(lastIdx, match.index) });
    }

    const raw = match[0];
    let isBlock = false;
    let formula = '';

    if (raw.startsWith('$$') && raw.endsWith('$$')) {
      isBlock = true;
      formula = raw.slice(2, -2).trim();
    } else if (raw.startsWith('\\[') && raw.endsWith('\\]')) {
      isBlock = true;
      formula = raw.slice(2, -2).trim();
    } else if (raw.startsWith('\\(') && raw.endsWith('\\)')) {
      isBlock = false;
      formula = raw.slice(2, -2).trim();
    } else if (raw.startsWith('$') && raw.endsWith('$')) {
      isBlock = false;
      formula = raw.slice(1, -1).trim();
    }

    parts.push({ type: 'math', content: formula, isBlock, raw });
    lastIdx = match.index + raw.length;
  }

  if (lastIdx < text.length) {
    parts.push({ type: 'text', content: text.slice(lastIdx) });
  }

  return (
    <span className={className}>
      {parts.map((p, idx) => {
        if (p.type === 'text') {
          return <span key={idx}>{p.content}</span>;
        }

        try {
          const html = katex.renderToString(p.content, {
            displayMode: p.isBlock,
            throwOnError: false,
          });
          return (
            <span
              key={idx}
              className={p.isBlock ? 'block my-2 text-center' : 'inline-block px-0.5'}
              dangerouslySetInnerHTML={{ __html: html }}
            />
          );
        } catch (e) {
          return <span key={idx}>{p.raw}</span>;
        }
      })}
    </span>
  );
}
