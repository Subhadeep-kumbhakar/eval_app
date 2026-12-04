import axios, { AxiosRequestConfig, AxiosResponse } from 'axios';
import type {
  ClassRoom,
  Exam,
  ExamAttempt,
  PageParams,
  Profile,
  Submission,
  TaskCreateResponse,
  TaskStatusResponse,
} from './types';

/**
 * Axios client for the FastAPI backend.
 * Injects the JWT bearer token and clears the session on 401.
 */
function getApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    // Behind nginx (port 80/443 or none): same-origin relative paths.
    if (!window.location.port || window.location.port === '80' || window.location.port === '443') {
      return '';
    }
    // Vite dev server: talk to FastAPI directly.
    if (window.location.port === '5173') {
      return 'http://localhost:8000';
    }
  }
  const rawApiUrl = import.meta.env.VITE_API_URL as string | undefined;
  if (rawApiUrl && rawApiUrl !== 'http://localhost:8000') {
    return rawApiUrl;
  }
  return '';
}

const SESSION_KEYS = ['eval_token', 'eval_role', 'eval_user_id', 'eval_user_name'];

const API_BASE_URL = getApiBaseUrl();

const http = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

http.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('eval_token');
    if (token) {
      config.headers.set('Authorization', `Bearer ${token}`);
    }
    return config;
  },
  (error) => Promise.reject(error)
);

http.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401 && !error.config?.url?.includes('/auth/login')) {
      console.warn('[Evaluate API] Session expired or unauthorized. Clearing stored token.');
      SESSION_KEYS.forEach((k) => localStorage.removeItem(k));
      window.dispatchEvent(new Event('eval_auth_change'));
    }
    return Promise.reject(error);
  }
);

const multipart: AxiosRequestConfig = { headers: { 'Content-Type': 'multipart/form-data' } };

type R<T> = Promise<AxiosResponse<T>>;

const API = {
  baseURL: API_BASE_URL,

  // Generic helpers (untyped; prefer the typed methods below in new code)
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  get: <T = any>(url: string, config?: AxiosRequestConfig): R<T> => http.get<T>(url, config),
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  post: <T = any>(url: string, data?: unknown, config?: AxiosRequestConfig): R<T> => http.post<T>(url, data, config),
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  put: <T = any>(url: string, data?: unknown, config?: AxiosRequestConfig): R<T> => http.put<T>(url, data, config),
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  delete: <T = any>(url: string, config?: AxiosRequestConfig): R<T> => http.delete<T>(url, config),

  // Auth
  me: (): R<Profile> => http.get('/auth/me'),

  // Exams
  listExams: (params?: PageParams): R<Exam[]> => http.get('/exams/', { params }),
  listStudentExams: (params?: PageParams): R<Exam[]> => http.get('/student/exams', { params }),
  getExam: (examId: number | string): R<Exam> => http.get(`/exams/${examId}`),
  deleteExam: (examId: number): R<{ message: string; deleted_submissions: number }> => http.delete(`/exams/${examId}`),
  generateExam: (formData: FormData): R<TaskCreateResponse> => http.post('/exams/generate-ai', formData, multipart),

  // Submissions and timed attempts
  startAttempt: (examId: number | string): R<ExamAttempt> => http.post(`/submissions/start/${examId}`),
  submitAnswers: (examId: number, answers: Record<string, string>): R<Submission> =>
    http.post('/submissions/', { exam_id: examId, answers }),
  listSubmissions: (params?: PageParams): R<Submission[]> => http.get('/submissions/', { params }),
  listMySubmissions: (params?: PageParams): R<Submission[]> => http.get('/submissions/student', { params }),

  // Classes
  listClasses: (params?: PageParams): R<ClassRoom[]> => http.get('/classes', { params }),
  listStudentClasses: (params?: PageParams): R<ClassRoom[]> => http.get('/student/classes', { params }),

  // Background tasks
  getTask: (taskId: number | string): R<TaskStatusResponse> => http.get(`/tasks/${taskId}`),

  // University exam patterns
  uploadPreviousPaper: (formData: FormData) => http.post('/patterns/papers/upload', formData, multipart),
  getPreviousPapers: (params?: Record<string, unknown>) => http.get('/patterns/papers', { params }),
  deletePreviousPaper: (paperId: number) => http.delete(`/patterns/papers/${paperId}`),
  startPaperAnalysis: (data: { subject: string; university: string; paper_ids?: number[] }): R<TaskCreateResponse> =>
    http.post('/patterns/analyze', data),
  getPatternProfiles: (params?: Record<string, unknown>) => http.get('/patterns/profiles', { params }),
  getPatternProfile: (profileId: number) => http.get(`/patterns/profiles/${profileId}`),
  getPaperAnalysis: (paperId: number) => http.get(`/patterns/papers/${paperId}/analysis`),
};

export default API;
