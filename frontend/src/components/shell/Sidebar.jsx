import { Settings, LogOut, Compass } from 'lucide-react';
import { cn } from '../cn';

export default function Sidebar({ nav, view, role, collapsed, onGo, onLogout, user }) {
  return (
    <div className="flex flex-col h-full bg-[#FAF8F5] border-r border-[#E7E4DC]">
      <div className={cn('flex items-center gap-2.5 px-5 h-16 shrink-0 border-b border-[#E7E4DC]', collapsed && 'justify-center px-0')}>
        <div className="w-8 h-8 rounded-full bg-[#16382C] text-white flex items-center justify-center shrink-0">
          <Compass size={16} />
        </div>
        {!collapsed && (
          <div className="leading-tight">
            <div className="font-serif text-xl font-normal tracking-normal text-[#1C2421]">evaluate.</div>
            <div className="text-[10px] font-medium text-[#969E99] uppercase tracking-widest font-sans">Examination AI</div>
          </div>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto px-3.5 py-4 space-y-1">
        {!collapsed && (
          <div className="px-3 pt-1 pb-2 text-[11px] font-medium uppercase tracking-wider text-[#969E99] font-sans">
            {role === 'teacher' ? 'Teaching & Rubrics' : 'Focus Space'}
          </div>
        )}
        {nav.map((item) => {
          const active = view === item.id;
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              onClick={() => onGo(item.id)}
              className={cn(
                'flex items-center gap-3 w-full rounded-xl px-3.5 py-2.5 text-xs sm:text-[13px] transition-all duration-150',
                collapsed && 'justify-center px-0',
                active
                  ? 'bg-[#E8EFE9] text-[#16382C] font-semibold shadow-xs'
                  : 'text-[#616B66] hover:bg-white hover:text-[#1C2421]'
              )}
              aria-current={active ? 'page' : undefined}
            >
              <Icon size={16} strokeWidth={active ? 2.2 : 1.8} className="shrink-0" />
              {!collapsed && <span className="truncate">{item.label}</span>}
              {item.accent && !collapsed && (
                <span className="ml-auto w-1.5 h-1.5 rounded-full bg-[#E05D38]" />
              )}
            </button>
          );
        })}

        {!collapsed && (
          <div className="px-3 pt-5 pb-2 text-[11px] font-medium uppercase tracking-wider text-[#969E99] font-sans">
            Workspace
          </div>
        )}
        <button 
          onClick={() => onGo('settings')} 
          className={cn(
            'flex items-center gap-3 w-full rounded-xl px-3.5 py-2.5 text-xs sm:text-[13px] font-medium transition-colors',
            collapsed && 'justify-center px-0',
            view === 'settings' ? 'bg-[#E8EFE9] text-[#16382C] font-semibold' : 'text-[#616B66] hover:bg-white'
          )}
        >
          <Settings size={16} className="shrink-0" />
          {!collapsed && <span>Settings</span>}
        </button>
        <button 
          onClick={onLogout} 
          className={cn(
            'flex items-center gap-3 w-full rounded-xl px-3.5 py-2.5 text-xs sm:text-[13px] font-medium text-[#616B66] hover:bg-rose-50 hover:text-rose-700 transition-colors',
            collapsed && 'justify-center px-0'
          )}
        >
          <LogOut size={16} className="shrink-0" />
          {!collapsed && <span>Logout</span>}
        </button>
      </nav>

      <div className={cn('px-4 py-3.5 border-t border-[#E7E4DC] bg-white', collapsed && 'flex justify-center px-0')}>
        <div className={cn('flex items-center gap-2.5', collapsed && 'flex-col')}>
          <div className="w-8 h-8 rounded-full bg-[#E8EFE9] text-[#16382C] font-serif font-bold text-xs flex items-center justify-center shrink-0">
            {user.name?.charAt(0) || 'U'}
          </div>
          {!collapsed && (
            <div className="flex-1 min-w-0 leading-tight">
              <div className="text-xs font-semibold text-[#1C2421] truncate">{user.name}</div>
              <div className="text-[11px] text-[#969E99] capitalize font-sans">{user.role}</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
