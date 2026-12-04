import React, { useState, useEffect, useRef } from 'react';
import API from '../api';
import { Sparkles, AlertCircle, RefreshCw } from 'lucide-react';
import { Badge, useToast } from './ui';
import PaperUploadCard from './university-pattern/PaperUploadCard';
import PapersPanel from './university-pattern/PapersPanel';
import PatternProfileDashboard from './university-pattern/PatternProfileDashboard';

function UniversityPattern({ onGoCreate }) {
  const toast = useToast();

  // State
  const [papers, setPapers] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [selectedProfile, setSelectedProfile] = useState(null);
  const [loadingPapers, setLoadingPapers] = useState(false);

  // Upload Form State
  const [uploadSubject, setUploadSubject] = useState('Theory of Computation');
  const [uploadUniversity, setUploadUniversity] = useState('Anna University');
  const [uploadSemester, setUploadSemester] = useState('Semester 5');
  const [uploadYear, setUploadYear] = useState(new Date().getFullYear() - 1);
  const [uploadExamType, setUploadExamType] = useState('Final');
  const [uploadFile, setUploadFile] = useState(null);
  const [uploading, setUploading] = useState(false);

  // Analysis Task State
  const [analyzing, setAnalyzing] = useState(false);
  const [taskProgress, setTaskProgress] = useState(0);
  const [taskMessage, setTaskMessage] = useState('');
  const pollTimerRef = useRef(null);

  // Filter State
  const [filterSubject] = useState('');
  const [filterUniversity] = useState('');

  // Fetch Papers & Profiles
  const fetchPapers = async () => {
    setLoadingPapers(true);
    try {
      const res = await API.getPreviousPapers({
        subject: filterSubject || undefined,
        university: filterUniversity || undefined,
      });
      setPapers(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error('Failed to load papers:', err);
      setPapers([]);
    } finally {
      setLoadingPapers(false);
    }
  };

  const fetchProfiles = async () => {
    try {
      const res = await API.getPatternProfiles();
      const list = Array.isArray(res.data) ? res.data : [];
      setProfiles(list);
      if (list.length > 0 && !selectedProfile) {
        setSelectedProfile(list[0]);
      }
    } catch (err) {
      console.error('Failed to load profiles:', err);
      setProfiles([]);
    }
  };

  useEffect(() => {
    fetchPapers();
    fetchProfiles();
    return () => {
      if (pollTimerRef.current) clearTimeout(pollTimerRef.current);
    };
  }, []);

  // Poll Task Status
  const pollTask = async (taskId) => {
    try {
      const res = await API.get(`/tasks/${taskId}`);
      const job = res.data;
      if (!job) return;

      setTaskProgress(job.progress || 0);
      setTaskMessage(job.message || 'Analyzing exam patterns...');

      if (job.status === 'COMPLETED') {
        setAnalyzing(false);
        toast.push('Exam Pattern Analysis complete! Profile updated.', 'success');
        fetchPapers();
        fetchProfiles();
        if (job.result_metadata?.profile_id) {
          try {
            const pRes = await API.getPatternProfile(job.result_metadata.profile_id);
            setSelectedProfile(pRes.data);
          } catch (e) {
            console.error(e);
          }
        }
        return;
      }

      if (job.status === 'FAILED') {
        setAnalyzing(false);
        toast.push(job.error || 'Pattern analysis task failed.', 'error');
        fetchPapers();
        return;
      }

      pollTimerRef.current = setTimeout(() => pollTask(taskId), 2000);
    } catch (err) {
      console.warn('Polling error:', err);
      pollTimerRef.current = setTimeout(() => pollTask(taskId), 3000);
    }
  };

  // Upload Paper Handler
  const handleUpload = async (e) => {
    e.preventDefault();
    if (!uploadFile) {
      toast.push('Please select a PDF previous exam paper to upload', 'error');
      return;
    }
    if (!uploadSubject.trim() || !uploadUniversity.trim()) {
      toast.push('Subject and University are required fields', 'error');
      return;
    }

    setUploading(true);
    const formData = new FormData();
    formData.append('subject', uploadSubject.trim());
    formData.append('university', uploadUniversity.trim());
    formData.append('semester', uploadSemester.trim());
    formData.append('year', uploadYear);
    formData.append('exam_type', uploadExamType);
    formData.append('pdf_file', uploadFile);

    try {
      await API.uploadPreviousPaper(formData);
      toast.push(`Paper '${uploadFile.name}' uploaded successfully!`, 'success');
      setUploadFile(null);
      // Reset file input
      const fileInput = document.getElementById('paper-pdf-file');
      if (fileInput) fileInput.value = '';
      fetchPapers();
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Upload failed. Please try again.';
      toast.push(msg, 'error');
    } finally {
      setUploading(false);
    }
  };

  // Delete Paper Handler
  const handleDeletePaper = async (paperId, title) => {
    if (!window.confirm(`Are you sure you want to delete '${title}'?`)) return;
    try {
      await API.deletePreviousPaper(paperId);
      toast.push('Paper deleted successfully', 'success');
      setPapers((prev) => prev.filter((p) => p.id !== paperId));
    } catch (err) {
      toast.push(err.response?.data?.detail || 'Failed to delete paper', 'error');
    }
  };

  // Trigger Analysis Handler
  const handleStartAnalysis = async () => {
    if (papers.length === 0) {
      toast.push('Please upload at least one previous paper first', 'error');
      return;
    }

    const targetSubj = uploadSubject || (papers[0] && papers[0].subject) || 'General';
    const targetUniv = uploadUniversity || (papers[0] && papers[0].university) || 'University';

    setAnalyzing(true);
    setTaskProgress(5);
    setTaskMessage('Queueing previous exam papers for AI pattern analysis...');

    try {
      const res = await API.startPaperAnalysis({
        subject: targetSubj,
        university: targetUniv,
      });

      const taskId = res.data?.task_id || res.data?.id;
      if (!taskId) throw new Error('No task ID returned');

      toast.push('Pattern analysis task dispatched to Celery worker!', 'info');
      pollTimerRef.current = setTimeout(() => pollTask(taskId), 2000);
    } catch (err) {
      setAnalyzing(false);
      const msg = err.response?.data?.detail || err.message || 'Failed to start analysis.';
      toast.push(msg, 'error');
    }
  };

  const profData = typeof selectedProfile?.profile_data === 'string'
    ? (() => { try { return JSON.parse(selectedProfile.profile_data); } catch { return {}; } })()
    : (selectedProfile?.profile_data || {});

  return (
    <div className="max-w-6xl mx-auto space-y-8 font-sans pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#E7E4DC] pb-5">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs uppercase tracking-widest text-[#969E99] font-medium font-sans">
              Phase 2 Intelligence
            </span>
            <Badge tone="emerald">Pattern Analyzer Active</Badge>
          </div>
          <h1 className="font-serif text-3xl sm:text-4xl font-normal text-[#1C2421] mt-1">
            University Exam Pattern Analyzer
          </h1>
          <p className="text-xs sm:text-sm text-[#616B66] mt-1">
            Upload previous-year question papers to automatically extract structural distributions, cognitive levels, and university-specific setting habits.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => { fetchPapers(); fetchProfiles(); }}
            className="p-2.5 rounded-xl border border-[#E7E4DC] text-[#616B66] hover:text-[#1C2421] hover:bg-white transition-colors"
            title="Refresh Data"
          >
            <RefreshCw size={15} />
          </button>
          {onGoCreate && (
            <button
              type="button"
              onClick={onGoCreate}
              className="bg-[#16382C] hover:bg-[#112E24] text-white px-4 py-2.5 rounded-xl font-medium text-xs sm:text-sm flex items-center gap-2 transition-colors shadow-xs"
            >
              <Sparkles size={14} className="text-[#E05D38]" />
              <span>Create Exam Paper</span>
            </button>
          )}
        </div>
      </div>

      {/* SECTION 1: UPLOAD PREVIOUS PAPER CARD */}
      <PaperUploadCard
        handleUpload={handleUpload}
        setUploadExamType={setUploadExamType}
        setUploadFile={setUploadFile}
        setUploadSemester={setUploadSemester}
        setUploadSubject={setUploadSubject}
        setUploadUniversity={setUploadUniversity}
        setUploadYear={setUploadYear}
        uploadExamType={uploadExamType}
        uploadFile={uploadFile}
        uploadSemester={uploadSemester}
        uploadSubject={uploadSubject}
        uploadUniversity={uploadUniversity}
        uploadYear={uploadYear}
        uploading={uploading}
      />

      {/* SECTION 2: UPLOADED PAPERS & ANALYSIS DISPATCH */}
      <PapersPanel
        analyzing={analyzing}
        handleDeletePaper={handleDeletePaper}
        handleStartAnalysis={handleStartAnalysis}
        loadingPapers={loadingPapers}
        papers={papers}
        taskMessage={taskMessage}
        taskProgress={taskProgress}
      />

      {/* SECTION 3: UNIVERSITY PATTERN PROFILE DASHBOARD */}
      <PatternProfileDashboard
        profData={profData}
        profiles={profiles}
        selectedProfile={selectedProfile}
        setSelectedProfile={setSelectedProfile}
      />
    </div>
  );
}

class PatternErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }
  componentDidCatch(error, info) {
    console.error("UniversityPattern caught error:", error, info);
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="max-w-2xl mx-auto p-8 my-8 rounded-3xl bg-white border border-[#E7E4DC] shadow-xs text-center space-y-3 font-sans">
          <div className="w-12 h-12 mx-auto rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center">
            <AlertCircle size={22} />
          </div>
          <h2 className="font-serif text-xl text-[#1C2421]">University Pattern Analyzer Notice</h2>
          <p className="text-xs text-[#616B66] max-w-md mx-auto">
            {this.state.error?.message || "An unexpected error occurred while loading this view."}
          </p>
          <button
            type="button"
            onClick={() => { this.setState({ hasError: false }); window.location.reload(); }}
            className="bg-[#16382C] text-white px-5 py-2 rounded-xl text-xs font-medium hover:bg-[#112E24] transition-colors cursor-pointer"
          >
            Reload Page
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

export default function SafeUniversityPattern(props) {
  return (
    <PatternErrorBoundary>
      <UniversityPattern {...props} />
    </PatternErrorBoundary>
  );
}
