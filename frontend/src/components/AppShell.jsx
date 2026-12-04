import { useState, useEffect, useCallback, useMemo } from 'react';
import { Navigate, Route, Routes, useLocation, useMatch, useNavigate, useParams } from 'react-router-dom';
import API from '../api';
import { useToast } from './ui';
import TeacherDashboard from './TeacherDashboard';
import StudentDashboard from './StudentDashboard';
import CreateExam from './CreateExam';
import ExamPaper from './ExamPaper';
import ExamTaking from './ExamTaking';
import QuestionBank from './QuestionBank';
import Results from './Results';
import Analytics from './Analytics';
import Students from './Students';
import ClassManagement from './ClassManagement';
import UniversityPattern from './UniversityPattern';
import { Settings as SettingsPage } from './Settings';
import { ExamsGrid } from './Exams';
import { DefaultView } from './DefaultView';
import Sidebar from './shell/Sidebar';
import Header from './shell/Header';
import CommandPalette from './shell/CommandPalette';
import { APP_BASE, examPath, navFor, pathFor, takeExamPath } from './shell/nav';

/**
 * Logged-in layout. Rendered at /app/*; the first path segment is the page
 * (/app/results), and exams are deep-linkable (/app/exams/:id, /app/exams/:id/take).
 */
export function AppShell({ token, setToken, role, setRole }) {
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const takingMatch = useMatch(`${APP_BASE}/exams/:examId/take`);

  const [exams, setExams] = useState([]);
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem('eval_theme') || 'light');
  const [compact, setCompact] = useState(() => localStorage.getItem('eval_compact') === '1');
  const [cmdOpen, setCmdOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profile, setProfile] = useState(null);

  // /app/<view>/... -> <view>
  const view = location.pathname.slice(APP_BASE.length).split('/').filter(Boolean)[0] || 'dashboard';
  const nav = navFor(role);
  const allowedViews = useMemo(() => new Set([...nav.map((n) => n.id), 'settings', 'exams']), [nav]);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('eval_theme', theme);
  }, [theme]);
  useEffect(() => {
    localStorage.setItem('eval_compact', compact ? '1' : '0');
  }, [compact]);

  const fetchExams = useCallback(async () => {
    try {
      const endpoint = role === 'student' ? '/student/exams' : '/exams/';
      const res = await API.get(endpoint);
      setExams(res.data || []);
    } catch {
      toast.push('Could not load exams', 'error');
    }
  }, [role]); // eslint-disable-line react-hooks/exhaustive-deps

  const fetchSubmissions = useCallback(async () => {
    try {
      const endpoint = role === 'teacher' ? '/submissions/' : '/submissions/student';
      const res = await API.get(endpoint);
      setSubmissions(res.data || []);
    } catch (e) {
      console.error(e);
    }
  }, [role]);

  useEffect(() => {
    if (!token) return;
    (async () => {
      setLoading(true);
      await Promise.all([fetchExams(), fetchSubmissions()]);
      setLoading(false);
    })();
  }, [token, role, fetchExams, fetchSubmissions]);

  useEffect(() => {
    const onKey = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  useEffect(() => {
    if (!token) return;
    API.get('/auth/me')
      .then((res) => {
        setProfile(res.data);
        if (res.data?.name) localStorage.setItem('eval_user_name', res.data.name);
      })
      .catch((e) => console.warn('Profile load:', e.message));
  }, [token]);

  const go = (id) => {
    if (allowedViews.has(id)) {
      navigate(pathFor(id));
      setDrawerOpen(false);
      setProfileOpen(false);
    }
  };
  const openExam = (exam) => navigate(examPath(exam.id), { state: { from: location.pathname } });
  const startExam = (exam) => navigate(takeExamPath(exam.id));

  const logout = () => {
    ['eval_token', 'eval_role', 'eval_user_id', 'eval_user_name'].forEach((k) => localStorage.removeItem(k));
    setToken(null);
  };

  const user = useMemo(
    () => ({
      name: profile?.name || localStorage.getItem('eval_user_name') || (role === 'teacher' ? 'Educator' : 'Student'),
      role: profile?.role || role,
      email: profile?.email || '',
    }),
    [profile, role]
  );

  if (!allowedViews.has(view)) {
    return <Navigate to={pathFor('dashboard')} replace />;
  }

  const page = renderPage({
    view, role, exams, submissions, loading, theme, setTheme, compact, setCompact,
    go, openExam, startExam, fetchExams,
  });

  const examRoutes = (
    <Routes>
      <Route
        path="exams/:examId/take"
        element={
          <ExamLoader exams={exams} role={role}>
            {(exam) => (
              <ExamTaking
                exam={exam}
                onExit={() => navigate(pathFor('dashboard'))}
                onSubmitted={() => {
                  fetchExams();
                  fetchSubmissions();
                  navigate(pathFor('results'), { replace: true });
                }}
              />
            )}
          </ExamLoader>
        }
      />
      <Route
        path="exams/:examId"
        element={
          <ExamLoader exams={exams} role={role}>
            {(exam) => (
              <ExamPaper
                exam={exam}
                onClose={() => navigate(location.state?.from || pathFor(role === 'student' ? 'my-exams' : 'exams'))}
              />
            )}
          </ExamLoader>
        }
      />
      <Route path="*" element={null} />
    </Routes>
  );

  // Taking an exam is full-screen: no sidebar, header or page underneath.
  if (takingMatch) return examRoutes;

  return (
    <div className="min-h-screen flex" style={{ background: 'var(--bg)', color: 'var(--text)' }}>
      {examRoutes}

      <aside
        className="hidden lg:flex flex-col fixed left-0 top-0 bottom-0 z-40 border-r hairline transition-[width] duration-200"
        style={{ width: sidebarCollapsed ? 76 : 256, background: 'var(--surface)' }}
      >
        <Sidebar nav={nav} view={view} role={role} collapsed={sidebarCollapsed} onGo={go} onLogout={logout} user={user} />
      </aside>

      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden modal-backdrop anim-fade-in" onClick={() => setDrawerOpen(false)}>
          <div
            className="h-full w-[280px] border-r hairline anim-slide-in"
            style={{ background: 'var(--surface)' }}
            onClick={(e) => e.stopPropagation()}
          >
            <Sidebar nav={nav} view={view} role={role} collapsed={false} onGo={go} onLogout={logout} user={user} />
          </div>
        </div>
      )}

      <div
        className="flex-1 flex flex-col min-w-0 transition-[margin] duration-200"
        style={{ marginLeft: sidebarCollapsed ? 76 : 256 }}
      >
        <Header
          role={role}
          view={view}
          setRole={setRole}
          sidebarCollapsed={sidebarCollapsed}
          setSidebarCollapsed={setSidebarCollapsed}
          setDrawerOpen={setDrawerOpen}
          setCmdOpen={setCmdOpen}
          notifOpen={notifOpen}
          setNotifOpen={setNotifOpen}
          profileOpen={profileOpen}
          setProfileOpen={setProfileOpen}
          user={user}
          go={go}
          logout={logout}
        />

        <main className="app-container flex-1 py-6 pb-16 w-full min-w-0">
          <div key={view} className="anim-fade-up">
            {page}
          </div>
        </main>
      </div>

      {cmdOpen && (
        <CommandPalette
          nav={nav}
          onGo={go}
          onClose={() => setCmdOpen(false)}
          exams={exams}
          onOpenExam={(e) => {
            openExam(e);
            setCmdOpen(false);
          }}
        />
      )}
    </div>
  );
}

function renderPage({
  view, role, exams, submissions, loading, theme, setTheme, compact, setCompact,
  go, openExam, startExam, fetchExams,
}) {
  switch (view) {
    case 'dashboard':
      return role === 'teacher' ? (
        <TeacherDashboard
          exams={exams}
          submissions={submissions}
          loading={loading}
          onCreate={() => go('create-exam')}
          onViewExam={openExam}
          onResults={() => go('results')}
        />
      ) : (
        <StudentDashboard exams={exams} submissions={submissions} loading={loading} onStart={startExam} onResults={() => go('results')} />
      );
    case 'classes':
    case 'my-classes':
      return <ClassManagement role={role} exams={exams} onStartExam={startExam} onViewExam={openExam} onRefreshExams={fetchExams} />;
    case 'create-exam':
      return (
        <CreateExam
          onRefreshExams={fetchExams}
          onGenerated={() => {
            fetchExams();
            go('exams');
          }}
        />
      );
    case 'exams':
    case 'my-exams':
      return <ExamsGrid exams={exams} role={role} loading={loading} onView={openExam} onStart={startExam} onCreate={() => go('create-exam')} />;
    case 'patterns':
      return <UniversityPattern onGoCreate={() => go('create-exam')} />;
    case 'question-bank':
      return <QuestionBank exams={exams} />;
    case 'results':
      return <Results exams={exams} submissions={submissions} role={role} />;
    case 'analytics':
      return <Analytics exams={exams} submissions={submissions} />;
    case 'performance':
      return <Analytics exams={exams} submissions={submissions} student />;
    case 'students':
      return <Students submissions={submissions} />;
    case 'practice':
      return <StudentDashboard exams={exams} submissions={submissions} loading={loading} onStart={startExam} onResults={() => go('results')} />;
    case 'settings':
      return <SettingsPage theme={theme} setTheme={setTheme} compact={compact} setCompact={setCompact} />;
    default:
      return <DefaultView />;
  }
}

/** Resolve :examId from the loaded list, or fetch it (deep link / page refresh). */
function ExamLoader({ exams, role, children }) {
  const { examId } = useParams();
  const fromList = exams.find((e) => String(e.id) === String(examId));
  const [fetched, setFetched] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (fromList) return;
    let cancelled = false;
    API.get(`/exams/${examId}`)
      .then((res) => !cancelled && setFetched(res.data))
      .catch((err) => !cancelled && setError(err.response?.data?.detail || 'Exam not found'));
    return () => {
      cancelled = true;
    };
  }, [examId, fromList]);

  const exam = fromList || fetched;
  if (error) return <Navigate to={pathFor(role === 'student' ? 'my-exams' : 'exams')} replace />;
  if (!exam) {
    return (
      <div className="fixed inset-0 z-[70] flex items-center justify-center text-sm text-[#616B66]" style={{ background: 'var(--bg)' }}>
        Loading exam…
      </div>
    );
  }
  return children(exam);
}

export default AppShell;
