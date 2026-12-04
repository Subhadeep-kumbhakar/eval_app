/**
 * Shapes of the FastAPI responses the frontend uses (see api/schemas.py).
 * Keep these in step with the backend schemas.
 */

export type Role = 'teacher' | 'student';
export type QuestionType = 'mcq' | 'fill_blanks' | 'subjective' | string;
export type TaskStatus = 'QUEUED' | 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';

export interface Question {
  id: number;
  exam_id?: number;
  question_number: number;
  question_type: QuestionType;
  question_text: string;
  options: string[];
  correct_answer?: string;
  marks: number;
  topic?: string;
  difficulty?: string;
  validation_status?: 'VALID' | 'FLAGGED' | 'REGENERATED' | null;
  validation_score?: number | null;
}

export interface Exam {
  id: number;
  teacher_id?: number;
  title: string;
  total_marks: number;
  num_mcq?: number;
  num_fill_blanks?: number;
  num_subjective?: number;
  evaluation_strictness?: 'easy' | 'medium' | 'hard' | string;
  duration_minutes?: number;
  max_attempts?: number;
  pattern_profile_id?: number | null;
  multimodal_metadata?: Record<string, unknown> | null;
  created_at?: string;
  questions?: Question[];
}

export interface QuestionEvaluation {
  question_id: number;
  question_number: number;
  question_text: string;
  question_type: QuestionType;
  student_answer: string;
  correct_answer: string;
  marks_awarded: number;
  max_marks: number;
  feedback: string;
  percentage?: number;
  confidence?: number;
  overall_assessment?: string;
  strengths?: string[];
  missing_points?: string[];
  improvement_suggestion?: string;
  evaluation_method?: string;
}

export interface Submission {
  id: number;
  exam_id: number;
  student_id: number;
  total_score: number;
  status: 'submitted' | 'evaluated' | string;
  answers: Record<string, string>;
  evaluations: Record<string, QuestionEvaluation>;
  submitted_at?: string;
  student?: { id: number; name: string; email?: string; roll_number?: string } | null;
}

export interface ExamAttempt {
  attempt_id: number;
  exam_id: number;
  started_at: string;
  deadline: string;
  duration_minutes: number;
  remaining_seconds: number;
  attempts_used: number;
  max_attempts: number;
}

export interface TaskCreateResponse {
  task_id: number;
  celery_task_id?: string | null;
  status: TaskStatus;
  message: string;
}

export interface TaskStatusResponse {
  task_id: number;
  celery_task_id?: string | null;
  task_type: string;
  status: TaskStatus;
  progress: number;
  message: string;
  error?: string | null;
  result_metadata?: Record<string, unknown> & {
    exam_id?: number;
    used_fallback_templates?: boolean;
    profile_id?: number;
  };
}

export interface ClassRoom {
  id: number;
  name: string;
  description: string;
  teacher_id: number;
  created_at?: string;
  student_count: number;
  exam_count: number;
}

export interface Profile {
  id: number;
  name: string;
  email: string;
  role: Role;
  subject?: string;
  roll_number?: string;
}

/** Optional skip/limit paging accepted by every list endpoint. */
export interface PageParams {
  skip?: number;
  limit?: number;
}
