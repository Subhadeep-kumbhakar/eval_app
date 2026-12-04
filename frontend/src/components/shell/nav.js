import {
  LayoutDashboard, FileText, Library, Plus, BarChart3, Users,
  GraduationCap, ClipboardCheck, Target, Compass,
} from 'lucide-react';

/** All in-app pages live under this prefix so they never collide with API paths
 * (/exams, /classes, /student ...) that Vite and nginx proxy to FastAPI. */
export const APP_BASE = '/app';

export const pathFor = (viewId) => `${APP_BASE}/${viewId}`;
export const examPath = (examId) => `${APP_BASE}/exams/${examId}`;
export const takeExamPath = (examId) => `${APP_BASE}/exams/${examId}/take`;

export const TEACHER_NAV = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'classes', label: 'Classes', icon: GraduationCap },
  { id: 'exams', label: 'Exams', icon: FileText },
  { id: 'question-bank', label: 'Question Bank', icon: Library },
  { id: 'patterns', label: 'University Patterns', icon: Compass },
  { id: 'create-exam', label: 'Create Exam', icon: Plus, accent: true },
  { id: 'results', label: 'Results', icon: ClipboardCheck },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'students', label: 'Students', icon: Users },
];

export const STUDENT_NAV = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'my-classes', label: 'My Classes', icon: GraduationCap },
  { id: 'my-exams', label: 'My Exams', icon: FileText },
  { id: 'practice', label: 'Practice', icon: Target },
  { id: 'performance', label: 'Performance', icon: BarChart3 },
  { id: 'results', label: 'Results', icon: ClipboardCheck },
];

export const VIEW_TITLES = {
  dashboard: 'Dashboard',
  classes: 'Classrooms & Cohorts',
  'my-classes': 'My Classes',
  exams: 'Exams',
  'my-exams': 'My Exams',
  'create-exam': 'Create Exam',
  'question-bank': 'Question Bank',
  patterns: 'University Exam Patterns',
  results: 'Results',
  analytics: 'Analytics',
  performance: 'Performance',
  students: 'Students',
  practice: 'Practice',
  settings: 'Settings',
};

export const navFor = (role) => (role === 'teacher' ? TEACHER_NAV : STUDENT_NAV);
