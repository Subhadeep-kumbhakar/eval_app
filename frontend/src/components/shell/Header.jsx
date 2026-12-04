import { Menu, PanelLeft, PanelLeftOpen, Search } from 'lucide-react';
import Breadcrumb from './Breadcrumb';
import NotifMenu from './NotifMenu';
import ProfileMenu from './ProfileMenu';

export default function Header({
  role, view, setRole, sidebarCollapsed, setSidebarCollapsed, setDrawerOpen, setCmdOpen,
  notifOpen, setNotifOpen, profileOpen, setProfileOpen, user, go, logout,
}) {
  return (
        <header className="sticky top-0 z-20 backdrop-blur-md border-b border-[#E7E4DC] bg-[#FAF8F5]/90">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-16 gap-3">
            <div className="flex items-center gap-3">
              <button
                className="p-2 rounded-lg text-[#616B66] hover:text-[#1C2421] hover:bg-white lg:hidden"
                onClick={() => setDrawerOpen(true)}
                aria-label="Open menu"
              >
                <Menu size={18} />
              </button>
              <button
                className="p-2 rounded-lg text-[#616B66] hover:text-[#1C2421] hover:bg-white hidden lg:inline-flex"
                onClick={() => setSidebarCollapsed((v) => !v)}
                aria-label="Collapse sidebar"
              >
                {sidebarCollapsed ? (
                  <PanelLeftOpen size={17} />
                ) : (
                  <PanelLeft size={17} />
                )}
              </button>
              <Breadcrumb role={role} view={view} />
            </div>

            <div className="flex items-center gap-2 sm:gap-3">
              {/* Role Toggle Pill in Header */}
              <div className="hidden sm:inline-flex items-center border border-[#E7E4DC] rounded-xl overflow-hidden p-0.5 bg-white text-xs">
                <button
                  onClick={() => {
                    setRole("teacher");
                    localStorage.setItem("eval_role", "teacher");
                  }}
                  className={`px-3 py-1 rounded-lg transition-all ${
                    role === "teacher"
                      ? "bg-[#E8EFE9] text-[#16382C] font-semibold"
                      : "text-[#616B66] hover:text-[#1C2421]"
                  }`}
                >
                  Teacher
                </button>
                <button
                  onClick={() => {
                    setRole("student");
                    localStorage.setItem("eval_role", "student");
                  }}
                  className={`px-3 py-1 rounded-lg transition-all ${
                    role === "student"
                      ? "bg-[#E8EFE9] text-[#16382C] font-semibold"
                      : "text-[#616B66] hover:text-[#1C2421]"
                  }`}
                >
                  Student
                </button>
              </div>

              <button
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-[#E7E4DC] bg-white text-xs text-[#616B66] hover:border-[#D8D4C8] hover:text-[#1C2421] transition-colors"
                onClick={() => setCmdOpen(true)}
                aria-label="Search"
              >
                <Search size={14} />
                <span className="hidden md:inline">Search…</span>
                <kbd className="hidden md:inline px-1 py-0.2 rounded border border-[#E7E4DC] text-[10px] text-[#969E99]">
                  ⌘K
                </kbd>
              </button>

              <NotifMenu role={role} open={notifOpen} setOpen={setNotifOpen} />
              <ProfileMenu
                user={user}
                open={profileOpen}
                setOpen={setProfileOpen}
                onGo={go}
                onLogout={logout}
              />
            </div>
          </div>
        </header>
  );
}
