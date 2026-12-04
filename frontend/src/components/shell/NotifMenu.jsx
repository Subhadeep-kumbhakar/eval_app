import { Bell } from 'lucide-react';

export default function NotifMenu({ role, open, setOpen }) {
  const items =
    role === 'teacher'
      ? [
          { id: 1, title: 'AI pending review', sub: '5 subjective answers waiting', time: '2m', tone: 'var(--warning)' },
          { id: 2, title: 'Exam published', sub: '"Midterm — Data Structures"', time: '1h', tone: 'var(--success)' },
          { id: 3, title: 'Questions generated', sub: '20 questions added to bank', time: '3h', tone: 'var(--primary)' },
        ]
      : [
          { id: 1, title: 'Your result is ready', sub: 'Data Structures Midterm', time: '1h', tone: 'var(--success)' },
          { id: 2, title: 'New exam assigned', sub: 'Algorithms Quiz', time: '5h', tone: 'var(--primary)' },
          { id: 3, title: '7-day streak!', sub: 'Keep it up 🎉', time: '1d', tone: 'var(--warning)' },
        ];
  return (
    <div className="relative">
      <button className="btn-ghost btn btn-sm relative" onClick={() => setOpen((v) => !v)} aria-label="Notifications">
        <Bell size={17} />
        <span className="absolute top-1 right-1 w-2 h-2 rounded-full" style={{ background: 'var(--danger)' }} />
      </button>
      {open && (
        <div className="absolute right-0 top-11 w-80 card shadow-lg anim-scale-in p-2 z-50" style={{ background: 'var(--surface)' }}>
          <div className="px-2 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-faint">Notifications</div>
          {items.map((n) => (
            <button key={n.id} className="flex items-start gap-2.5 w-full text-left px-2 py-2 rounded-lg hover:bg-[color:var(--surface-3)]">
              <span className="mt-1.5 w-2 h-2 rounded-full shrink-0" style={{ background: n.tone }} />
              <div className="min-w-0">
                <div className="text-[13px] font-medium">{n.title}</div>
                <div className="text-[11px] text-faint">{n.sub}</div>
              </div>
              <span className="ml-auto text-[11px] text-faint shrink-0">{n.time}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
