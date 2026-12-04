import { Settings, LogOut } from 'lucide-react';
import { Avatar } from '../ui';

export default function ProfileMenu({ user, open, setOpen, onGo, onLogout }) {
  return (
    <div className="relative">
      <button onClick={() => setOpen((v) => !v)} className="rounded-full focus-ring" aria-label="Profile menu">
        <Avatar name={user.name} size={32} />
      </button>
      {open && (
        <div className="absolute right-0 top-11 w-56 card shadow-lg anim-scale-in p-1.5 z-50" style={{ background: 'var(--surface)' }}>
          <div className="px-3 py-2.5 border-b hairline">
            <div className="text-[13.5px] font-semibold">{user.name}</div>
            <div className="text-[11.5px] text-faint capitalize">{user.role}</div>
          </div>
          <button onClick={() => { onGo('settings'); setOpen(false); }} className="flex items-center gap-2.5 w-full px-3 py-2 text-[13px] font-medium rounded-lg hover:bg-[color:var(--surface-3)]">
            <Settings size={15} /> Settings
          </button>
          <button onClick={onLogout} className="flex items-center gap-2.5 w-full px-3 py-2 text-[13px] font-medium text-[color:var(--danger)] rounded-lg hover:bg-[color:var(--danger-soft)]">
            <LogOut size={15} /> Logout
          </button>
        </div>
      )}
    </div>
  );
}
