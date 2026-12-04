import { useEffect, useState } from 'react';
import { Search, FileText } from 'lucide-react';

export default function CommandPalette({ nav, onGo, onClose, exams, onOpenExam }) {
  const [q, setQ] = useState('');
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);
  const filtered = nav.filter((n) => n.label.toLowerCase().includes(q.toLowerCase())).slice(0, 6);
  const filteredExams = exams.filter((e) => e.title.toLowerCase().includes(q.toLowerCase())).slice(0, 4);
  return (
    <div className="fixed inset-0 z-[60] modal-backdrop anim-fade-in flex items-start justify-center p-4 pt-[12vh]" onClick={onClose}>
      <div className="card w-full max-w-lg shadow-2xl anim-scale-in overflow-hidden" style={{ background: 'var(--surface)' }} onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center gap-2 px-4 py-3 border-b hairline">
          <Search size={16} style={{ color: 'var(--text-3)' }} />
          <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Jump to a page or exam…" className="flex-1 bg-transparent outline-none text-[14px]" />
          <kbd className="px-1.5 py-0.5 text-[10px] rounded-md border hairline text-faint">ESC</kbd>
        </div>
        <div className="p-2 max-h-80 overflow-y-auto">
          {filtered.length === 0 && filteredExams.length === 0 && <div className="px-3 py-6 text-center text-[13px] text-faint">No results for “{q}”</div>}
          {filtered.map((n) => (
            <button key={n.id} onClick={() => { onGo(n.id); onClose(); }} className="flex items-center gap-3 w-full px-3 py-2 rounded-lg text-[13.5px] font-medium hover:bg-[color:var(--surface-3)]">
              <n.icon size={16} style={{ color: 'var(--text-2)' }} /> {n.label}
            </button>
          ))}
          {filteredExams.length > 0 && <div className="px-3 pt-2 pb-1 text-[10.5px] font-semibold uppercase text-faint">Exams</div>}
          {filteredExams.map((e) => (
            <button key={e.id} onClick={() => onOpenExam(e)} className="flex items-center gap-3 w-full px-3 py-2 rounded-lg text-[13.5px] font-medium hover:bg-[color:var(--surface-3)]">
              <FileText size={16} style={{ color: 'var(--text-2)' }} /> {e.title}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
