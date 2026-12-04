import { useState, useRef, useEffect } from 'react';
import { Check } from 'lucide-react';
import API from '../api';
import { Badge, useToast } from './ui';

import UploadStep from './create-exam/UploadStep';
import RequirementsCard from './create-exam/RequirementsCard';
import BlueprintPreview from './create-exam/BlueprintPreview';
import ManualBlueprintForm from './create-exam/ManualBlueprintForm';
import GenerationProgress from './create-exam/GenerationProgress';
import RegenerationProgress from './create-exam/RegenerationProgress';
import MultimodalHighlights from './create-exam/MultimodalHighlights';
import QuestionReviewList from './create-exam/QuestionReviewList';

const STEPS = ['Study Material', 'Paper Blueprint', 'AI Generation & Preview'];

export default function CreateExam({ onGenerated, onRefreshExams }) {
  const toast = useToast();
  const [step, setStep] = useState(0);
  const [file, setFile] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [taskProgress, setTaskProgress] = useState(0);
  const [taskMessage, setTaskMessage] = useState('');
  const [createdExam, setCreatedExam] = useState(null);
  const [questions, setQuestions] = useState([]);

  // Phase 1: Natural-Language Requirements & Blueprint States
  const [naturalRequirements, setNaturalRequirements] = useState('');
  const [parsingRequirements, setParsingRequirements] = useState(false);
  const [parsedBlueprint, setParsedBlueprint] = useState(null);
  const [clarifications, setClarifications] = useState([]);
  const [clarificationAnswers, setClarificationAnswers] = useState({});
  const [showBlueprintPreview, setShowBlueprintPreview] = useState(false);

  // Phase 2 & 3: University Pattern Profile & Multimodal Selection
  const [patternProfiles, setPatternProfiles] = useState([]);
  const [selectedPatternId, setSelectedPatternId] = useState('');

  const isGeneratingRef = useRef(false);
  const pollTimerRef = useRef(null);
  const isMountedRef = useRef(true);

  // Fetch Phase 2 pattern profiles on mount
  useEffect(() => {
    API.getPatternProfiles()
      .then((res) => {
        if (Array.isArray(res.data)) {
          setPatternProfiles(res.data);
        }
      })
      .catch((err) => {
        console.warn('Could not fetch pattern profiles:', err);
      });
  }, []);

  // Stop polling helper that resets timers and guards
  const stopPolling = () => {
    if (pollTimerRef.current) {
      clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    isGeneratingRef.current = false;
    if (isMountedRef.current) {
      setGenerating(false);
    }
  };

  // Cleanup polling when component unmounts
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      if (pollTimerRef.current) {
        clearTimeout(pollTimerRef.current);
        pollTimerRef.current = null;
      }
    };
  }, []);

  const [config, setConfig] = useState({
    title: 'Computer Science Midterm Examination',
    subject: 'Computer Science',
    topic: 'Data Structures & Algorithms',
    total_marks: 50,
    duration: 60,
    max_attempts: 1,
    difficulty: 'medium',
    num_mcq: 3,
    num_fill_blanks: 2,
    num_subjective: 2,
  });

  const handleFileDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = Array.from(e.dataTransfer.files).find((f) => f.name.toLowerCase().endsWith('.pdf'));
    if (!dropped) {
      toast.push('Please upload a valid PDF document', 'error');
      return;
    }
    setFile(dropped);
  };

  const handleFileSelect = (e) => {
    const selected = e.target.files?.[0];
    if (selected) {
      if (!selected.name.toLowerCase().endsWith('.pdf')) {
        toast.push('Only PDF files are supported', 'error');
        return;
      }
      setFile(selected);
    }
  };

  // Poll GET /tasks/{task_id} every 2.5 seconds until COMPLETED or FAILED
  const pollTask = async (taskId) => {
    if (!isMountedRef.current) return;

    try {
      const res = await API.get(`/tasks/${taskId}`);
      const data = res.data;

      if (!isMountedRef.current) return;

      const rawStatus = (data?.status || '').toUpperCase();
      const progress = typeof data?.progress === 'number' ? data.progress : 0;
      const message = data?.message || '';

      setTaskProgress(progress);
      if (message) {
        setTaskMessage(message);
      }

      // 1. Task Completed Successfully
      if (rawStatus === 'COMPLETED') {
        stopPolling();
        if (data?.result_metadata?.used_fallback_templates) {
          toast.push(
            'Gemini was unavailable, so this paper uses generic TEMPLATE questions. Review and edit every question before assigning it.',
            'error'
          );
        } else {
          toast.push('Paper Generated Successfully! ✨', 'success');
        }

        // Refresh exam list after successful completion
        if (onRefreshExams) {
          try {
            onRefreshExams();
          } catch (e) {
            console.error('Error refreshing exams list:', e);
          }
        }

        // Fetch the generated exam and its questions from backend
        const examId = data?.result_metadata?.exam_id;
        if (examId) {
          try {
            const examRes = await API.get(`/exams/${examId}`);
            if (isMountedRef.current) {
              setCreatedExam(examRes.data);
              setQuestions(examRes.data.questions || []);
              setStep(2);
            }
            return;
          } catch (fetchErr) {
            console.error('Failed to fetch full generated exam details:', fetchErr);
          }
        }

        if (isMountedRef.current) {
          setCreatedExam(data?.result_metadata || null);
          setQuestions([]);
          setStep(2);
        }
        return;
      }

      // 2. Task Failed
      if (rawStatus === 'FAILED') {
        stopPolling();
        const errMsg = data?.error || data?.message || 'AI Paper generation failed. Please try again.';
        toast.push(errMsg, 'error');
        return;
      }

      // 3. Task Still PENDING / QUEUED / PROCESSING -> Poll again after 2.5s (no fixed timeout)
      pollTimerRef.current = setTimeout(() => {
        pollTask(taskId);
      }, 2500);

    } catch (err) {
      console.warn('Transient error polling exam task:', err);
      // On network error, retry polling after 3 seconds as long as still generating and mounted
      if (isMountedRef.current && isGeneratingRef.current) {
        pollTimerRef.current = setTimeout(() => {
          pollTask(taskId);
        }, 3000);
      }
    }
  };

  const handleParseRequirements = async () => {
    if (!naturalRequirements.trim()) {
      toast.push('Please enter some exam requirements in natural language first', 'error');
      return;
    }

    setParsingRequirements(true);
    try {
      const res = await API.post('/exams/requirements/parse', {
        subject: config.subject,
        total_marks: config.total_marks,
        duration_minutes: config.duration,
        requirements: naturalRequirements,
      });

      const bp = res.data?.blueprint;
      const cl = res.data?.clarifications || [];

      setParsedBlueprint(bp);
      setClarifications(cl);

      // Pre-fill default answers for clarifications
      const defaultAnswers = {};
      cl.forEach((_, idx) => {
        defaultAnswers[idx] = 2;
      });
      setClarificationAnswers(defaultAnswers);

      // Sync form config if blueprint extracted subject, total_marks or difficulty
      if (bp?.subject) {
        setConfig((prev) => ({ ...prev, subject: bp.subject }));
      }
      if (bp?.total_marks) {
        setConfig((prev) => ({ ...prev, total_marks: bp.total_marks }));
      }
      if (bp?.global_requirements?.difficulty) {
        setConfig((prev) => ({ ...prev, difficulty: bp.global_requirements.difficulty }));
      }

      setShowBlueprintPreview(true);
      if (cl.length > 0) {
        toast.push('AI parsed your requirements and identified points for clarification', 'info');
      } else {
        toast.push('AI successfully parsed your requirements into a Blueprint! ✨', 'success');
      }
    } catch (err) {
      console.error('Failed to parse requirements:', err);
      const msg = err.response?.data?.detail || err.message || 'Failed to understand requirements. Please try again.';
      toast.push(msg, 'error');
    } finally {
      setParsingRequirements(false);
    }
  };

  const handleApplyClarification = () => {
    if (!parsedBlueprint) return;
    const updated = { ...parsedBlueprint };
    const qList = [...(updated.questions || updated.question_requirements || [])];

    clarifications.forEach((clText, idx) => {
      const ansVal = Number(clarificationAnswers[idx]) || 1;
      const target = qList.find((item) => item.count === null || clText.toLowerCase().includes(item.topic?.toLowerCase()));
      if (target) {
        target.count = ansVal;
      } else if (qList[idx]) {
        qList[idx].count = ansVal;
      }
    });

    updated.questions = qList;
    updated.question_requirements = qList;
    setParsedBlueprint(updated);
    setClarifications([]);
    toast.push('Clarifications confirmed and applied to blueprint! ✨', 'success');
  };

  const handleGenerate = async (overrideBlueprint = null) => {
    // Prevent duplicate clicks & redundant Celery jobs
    if (generating || isGeneratingRef.current) {
      return;
    }

    if (!file) {
      toast.push('Please upload a course material PDF before generating', 'error');
      setStep(0);
      return;
    }

    isGeneratingRef.current = true;
    setGenerating(true);
    setTaskProgress(5);
    setTaskMessage('Uploading course material and dispatching AI synthesis task…');

    try {
      const activeBlueprint = (overrideBlueprint && (overrideBlueprint.questions || overrideBlueprint.question_requirements))
        ? overrideBlueprint
        : (parsedBlueprint && (parsedBlueprint.questions || parsedBlueprint.question_requirements) ? parsedBlueprint : null);

      const formData = new FormData();
      formData.append('title', config.title);
      formData.append('total_marks', config.total_marks);
      formData.append('num_mcq', config.num_mcq);
      formData.append('num_fill_blanks', config.num_fill_blanks);
      formData.append('num_subjective', config.num_subjective);
      formData.append('strictness', config.difficulty);
      formData.append('duration_minutes', config.duration || 45);
      formData.append('max_attempts', config.max_attempts || 1);
      formData.append('pdf_file', file);

      if (activeBlueprint) {
        formData.append('blueprint', JSON.stringify(activeBlueprint));
      }

      if (selectedPatternId) {
        formData.append('pattern_profile_id', selectedPatternId);
      }

      // POST /exams/generate-ai returns 202 with task_id
      const res = await API.post('/exams/generate-ai', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      const taskId = res.data?.task_id || res.data?.id || res.data?.celery_task_id;
      if (!taskId) {
        throw new Error(res.data?.detail || 'No task ID returned by server.');
      }

      setTaskMessage(res.data?.message || 'Task queued. Synthesizing questions with AI…');
      setTaskProgress(res.data?.progress || 10);

      // Start polling every 2-3 seconds
      pollTimerRef.current = setTimeout(() => {
        pollTask(taskId);
      }, 2000);

    } catch (err) {
      stopPolling();
      const msg = err.response?.data?.detail || err.message || 'AI Generation failed to start. Please check your PDF and try again.';
      toast.push(msg, 'error');
    }
  };

  const handlePublish = () => {
    toast.push('Exam published successfully! Students can now attempt it.', 'success');
    if (onGenerated) {
      onGenerated(createdExam);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-8 font-sans">
      {/* Header */}
      <div>
        <span className="text-xs uppercase tracking-widest text-[#969E99] font-medium font-sans">
          Examination Studio
        </span>
        <h1 className="font-serif text-3xl sm:text-4xl font-normal text-[#1C2421] mt-1">
          Create Examination Paper
        </h1>
        <p className="text-xs sm:text-sm text-[#616B66] mt-1">
          Upload course syllabus or lecture notes, configure blueprint weightages, and let AI synthesize rigorous questions with model answers.
        </p>
      </div>

      {/* Stepper Navigation */}
      <div className="flex items-center gap-3 border-b border-[#E7E4DC] pb-4">
        {STEPS.map((label, i) => {
          const active = step === i;
          const done = step > i;
          return (
            <button
              key={label}
              onClick={() => {
                if (!generating && done) setStep(i);
              }}
              disabled={generating || (!done && !active)}
              className={`flex items-center gap-2 text-xs font-medium transition-colors ${
                active 
                  ? 'text-[#16382C] font-semibold' 
                  : done && !generating 
                  ? 'text-[#616B66] hover:text-[#1C2421] cursor-pointer' 
                  : 'text-[#969E99] cursor-not-allowed'
              }`}
            >
              <span
                className={`w-6 h-6 rounded-full flex items-center justify-center text-[11px] font-bold ${
                  active
                    ? 'bg-[#16382C] text-white'
                    : done
                    ? 'bg-[#E8EFE9] text-[#16382C]'
                    : 'bg-[#FAF8F5] border border-[#E7E4DC] text-[#969E99]'
                }`}
              >
                {done ? <Check size={13} /> : i + 1}
              </span>
              <span>{label}</span>
              {i < STEPS.length - 1 && <span className="text-[#E7E4DC] ml-2">→</span>}
            </button>
          );
        })}
      </div>

      {/* STEP 0: Upload Course Material */}
      <UploadStep
        dragOver={dragOver}
        file={file}
        handleFileDrop={handleFileDrop}
        handleFileSelect={handleFileSelect}
        setDragOver={setDragOver}
        setFile={setFile}
        setStep={setStep}
        step={step}
        toast={toast}
      />

      {/* STEP 1: Configure Blueprint */}
      {step === 1 && (
        <div className="bg-white border border-[#E7E4DC] rounded-3xl p-8 sm:p-10 space-y-8 shadow-sm">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs uppercase tracking-widest text-[#969E99] font-medium font-sans">
                Configuration Stage
              </span>
              <Badge tone="sage">Phase 1 Enabled</Badge>
            </div>
            <h2 className="font-serif text-2xl sm:text-3xl font-normal text-[#1C2421]">
              2. Examination Requirements & Blueprint
            </h2>
            <p className="text-xs text-[#616B66] mt-1 font-sans">
              Describe your paper in natural English for automatic AI blueprint synthesis, or fine-tune specific question counts and weightages below.
            </p>
          </div>

          {/* 1. NATURAL-LANGUAGE EXAM REQUIREMENTS CARD */}
          <RequirementsCard
            handleParseRequirements={handleParseRequirements}
            naturalRequirements={naturalRequirements}
            parsingRequirements={parsingRequirements}
            setNaturalRequirements={setNaturalRequirements}
          />

          {/* 2. AI BLUEPRINT PREVIEW & CLARIFICATION CONTAINER */}
          <BlueprintPreview
            clarificationAnswers={clarificationAnswers}
            clarifications={clarifications}
            config={config}
            generating={generating}
            handleApplyClarification={handleApplyClarification}
            handleGenerate={handleGenerate}
            parsedBlueprint={parsedBlueprint}
            setClarificationAnswers={setClarificationAnswers}
            setShowBlueprintPreview={setShowBlueprintPreview}
            showBlueprintPreview={showBlueprintPreview}
          />

          {/* 3. MANUAL BLUEPRINT CONFIGURATION (Always accessible) */}
          <ManualBlueprintForm
            config={config}
            patternProfiles={patternProfiles}
            selectedPatternId={selectedPatternId}
            setConfig={setConfig}
            setSelectedPatternId={setSelectedPatternId}
          />

          {/* Live AI Progress Card */}
          <GenerationProgress
            generating={generating}
            handleGenerate={handleGenerate}
            setStep={setStep}
            taskMessage={taskMessage}
            taskProgress={taskProgress}
          />
        </div>
      )}

      {/* STEP 2: Review & Publish Exam */}
      {step === 2 && (
        <div className="bg-white border border-[#E7E4DC] rounded-3xl p-8 sm:p-10 space-y-6 shadow-sm">
          {/* Live Progress Card in Review step if regenerating */}
          <RegenerationProgress
            config={config}
            createdExam={createdExam}
            generating={generating}
            handleGenerate={handleGenerate}
            handlePublish={handlePublish}
            questions={questions}
            taskMessage={taskMessage}
            taskProgress={taskProgress}
          />

          {/* Multimodal Extraction Highlights */}
          <MultimodalHighlights
            createdExam={createdExam}
          />

          {/* Question List */}
          <QuestionReviewList
            generating={generating}
            handlePublish={handlePublish}
            questions={questions}
            setStep={setStep}
          />
        </div>
      )}
    </div>
  );
}