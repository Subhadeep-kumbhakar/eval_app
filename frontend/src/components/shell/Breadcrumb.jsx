import { VIEW_TITLES } from './nav';

export default function Breadcrumb({ role, view }) {
  return (
    <div className="flex items-center gap-2 text-[13px] font-medium">
      <span className="text-faint">{role === 'teacher' ? 'Teacher' : 'Student'}</span>
      <span className="text-faint">/</span>
      <span className="font-semibold">{VIEW_TITLES[view] || 'Dashboard'}</span>
    </div>
  );
}
