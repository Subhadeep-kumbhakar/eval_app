import { useState, useEffect, useCallback, useMemo } from 'react';
import { Plus, GraduationCap, Search, X, RefreshCw } from 'lucide-react';
import API from '../api';
import { Button, useToast } from './ui';
import ClassroomGrid from './class-management/ClassroomGrid';
import StudentsTab from './class-management/StudentsTab';
import ExamsTab from './class-management/ExamsTab';
import CreateClassModal from './class-management/CreateClassModal';

export default function ClassManagement({ role, exams = [], onStartExam, onViewExam, onRefreshExams }) {
  const toast = useToast();
  const isTeacher = role === 'teacher';

  // Core State
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  // Teacher Modals & Detail View
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newClassName, setNewClassName] = useState('');
  const [newClassDesc, setNewClassDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // Selected Class Management Drawer/Modal
  const [selectedClass, setSelectedClass] = useState(null);
  const [classTab, setClassTab] = useState('students'); // 'students' | 'exams'
  const [enrolledStudents, setEnrolledStudents] = useState([]);
  const [loadingStudents, setLoadingStudents] = useState(false);
  const [availableStudents, setAvailableStudents] = useState([]);
  const [selectedStudentToAdd, setSelectedStudentToAdd] = useState('');
  const [addingStudent, setAddingStudent] = useState(false);

  // Class Exams State
  const [classExams, setClassExams] = useState([]);
  const [loadingClassExams, setLoadingClassExams] = useState(false);
  const [selectedExamToAssign, setSelectedExamToAssign] = useState('');
  const [assignmentDueDate, setAssignmentDueDate] = useState('');
  const [assigningExam, setAssigningExam] = useState(false);

  // Fetch classes based on role
  const fetchClasses = useCallback(async () => {
    setLoading(true);
    try {
      const endpoint = isTeacher ? '/classes' : '/student/classes';
      const res = await API.get(endpoint);
      setClasses(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error('Failed to load classes:', err);
      toast?.push?.(err.response?.data?.detail || 'Could not load classes', 'error');
      setClasses([]);
    } finally {
      setLoading(false);
    }
  }, [isTeacher]);

  useEffect(() => {
    fetchClasses();
  }, [fetchClasses]);

  // Teacher: Load available registered students for enrollment
  const fetchAvailableStudents = useCallback(async () => {
    if (!isTeacher) return;
    try {
      const res = await API.get('/classes/available-students');
      setAvailableStudents(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error('Failed to fetch students directory:', err);
      setAvailableStudents([]);
    }
  }, [isTeacher]);

  useEffect(() => {
    if (isTeacher) {
      fetchAvailableStudents();
    }
  }, [isTeacher, fetchAvailableStudents]);

  // Teacher: Fetch enrolled students for selected class
  const fetchClassStudents = useCallback(async (classId) => {
    setLoadingStudents(true);
    try {
      const res = await API.get(`/classes/${classId}/students`);
      setEnrolledStudents(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error('Failed to fetch class students:', err);
      toast?.push?.(err.response?.data?.detail || 'Could not load students for this class', 'error');
      setEnrolledStudents([]);
    } finally {
      setLoadingStudents(false);
    }
  }, []);

  // Fetch exams assigned to selected class (works for both Teacher and Student)
  const fetchClassExams = useCallback(async (classId) => {
    setLoadingClassExams(true);
    try {
      const res = await API.get(`/classes/${classId}/exams`);
      setClassExams(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error('Failed to fetch class exams:', err);
      toast?.push?.(err.response?.data?.detail || 'Could not load assigned exams for this class', 'error');
      setClassExams([]);
    } finally {
      setLoadingClassExams(false);
    }
  }, []);

  // Open class detail view
  const handleOpenClass = (cls) => {
    setSelectedClass(cls);
    if (isTeacher) {
      setClassTab('students');
      fetchClassStudents(cls.id);
      fetchClassExams(cls.id);
    } else {
      setClassTab('exams');
      fetchClassExams(cls.id);
    }
  };

  // Close class detail view
  const handleCloseClass = () => {
    setSelectedClass(null);
    setEnrolledStudents([]);
    setClassExams([]);
  };

  // Teacher: Create Classroom
  const handleCreateClass = async (e) => {
    e.preventDefault();
    const name = newClassName.trim();
    if (!name) {
      toast.push('Classroom name is required', 'error');
      return;
    }

    setCreating(true);
    try {
      const res = await API.post('/classes', {
        name,
        description: newClassDesc.trim(),
      });
      toast.push(`Classroom "${res.data.name}" created successfully!`, 'success');
      setNewClassName('');
      setNewClassDesc('');
      setCreateModalOpen(false);
      fetchClasses();
    } catch (err) {
      toast.push(err.response?.data?.detail || 'Failed to create classroom', 'error');
    } finally {
      setCreating(false);
    }
  };

  // Teacher: Delete Classroom
  const handleDeleteClass = async (classId, className) => {
    if (!window.confirm(`Are you sure you want to delete "${className}"? This will unassign all exams and remove enrolled students from this cohort.`)) {
      return;
    }

    try {
      await API.delete(`/classes/${classId}`);
      toast.push(`Classroom "${className}" deleted`, 'success');
      if (selectedClass?.id === classId) {
        handleCloseClass();
      }
      fetchClasses();
    } catch (err) {
      toast.push(err.response?.data?.detail || 'Failed to delete classroom', 'error');
    }
  };

  // Teacher: Enroll Student
  const handleEnrollStudent = async () => {
    if (!selectedClass || !selectedStudentToAdd) return;
    setAddingStudent(true);
    try {
      await API.post(`/classes/${selectedClass.id}/students/${selectedStudentToAdd}`);
      toast.push('Student enrolled successfully!', 'success');
      setSelectedStudentToAdd('');
      fetchClassStudents(selectedClass.id);
      fetchClasses(); // Update student count badge
    } catch (err) {
      toast.push(err.response?.data?.detail || 'Failed to enroll student', 'error');
    } finally {
      setAddingStudent(false);
    }
  };

  // Teacher: Remove Student from Class
  const handleRemoveStudent = async (studentId, studentName) => {
    if (!selectedClass) return;
    if (!window.confirm(`Remove ${studentName} from "${selectedClass.name}"?`)) return;

    try {
      await API.delete(`/classes/${selectedClass.id}/students/${studentId}`);
      toast.push(`${studentName} removed from class`, 'success');
      fetchClassStudents(selectedClass.id);
      fetchClasses(); // Update student count badge
    } catch (err) {
      toast.push(err.response?.data?.detail || 'Failed to remove student', 'error');
    }
  };

  // Teacher: Assign Exam to Class
  const handleAssignExam = async () => {
    if (!selectedClass || !selectedExamToAssign) return;
    setAssigningExam(true);
    try {
      const payload = {};
      if (assignmentDueDate) {
        payload.due_date = new Date(assignmentDueDate).toISOString();
      }

      await API.post(`/exams/${selectedExamToAssign}/assign/${selectedClass.id}`, payload);
      toast.push('Exam assigned to class successfully!', 'success');
      setSelectedExamToAssign('');
      setAssignmentDueDate('');
      fetchClassExams(selectedClass.id);
      fetchClasses(); // Update exam count badge
      if (onRefreshExams) onRefreshExams();
    } catch (err) {
      toast.push(err.response?.data?.detail || 'Failed to assign exam', 'error');
    } finally {
      setAssigningExam(false);
    }
  };

  // Teacher: Unassign Exam from Class
  const handleUnassignExam = async (examId, examTitle) => {
    if (!selectedClass) return;
    if (!window.confirm(`Unassign "${examTitle}" from "${selectedClass.name}"? Students in this class will no longer be able to take it.`)) return;

    try {
      await API.delete(`/exams/${examId}/assign/${selectedClass.id}`);
      toast.push(`Exam unassigned from ${selectedClass.name}`, 'success');
      fetchClassExams(selectedClass.id);
      fetchClasses(); // Update exam count badge
      if (onRefreshExams) onRefreshExams();
    } catch (err) {
      toast.push(err.response?.data?.detail || 'Failed to unassign exam', 'error');
    }
  };

  // Filtered classes list
  const filteredClasses = useMemo(() => {
    if (!searchQuery) return classes;
    const q = searchQuery.toLowerCase();
    return classes.filter(
      (c) => c.name?.toLowerCase().includes(q) || c.description?.toLowerCase().includes(q)
    );
  }, [classes, searchQuery]);

  // Students not yet enrolled in the selected class
  const unEnrolledStudents = useMemo(() => {
    const enrolledIds = new Set(enrolledStudents.map((s) => s.id));
    return availableStudents.filter((s) => !enrolledIds.has(s.id));
  }, [availableStudents, enrolledStudents]);

  // Exams not yet assigned to the selected class
  const unAssignedExams = useMemo(() => {
    const assignedIds = new Set(classExams.map((e) => e.id));
    return exams.filter((e) => !assignedIds.has(e.id));
  }, [exams, classExams]);

  return (
    <div className="space-y-8 font-sans">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <span className="text-xs uppercase tracking-widest text-[#969E99] font-medium font-sans">
            {isTeacher ? 'Cohort & Access Control' : 'Enrolled Academics'}
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-normal text-[#1C2421] mt-1">
            {isTeacher ? 'Classrooms & Cohorts' : 'My Classes & Courses'}
          </h1>
          <p className="text-xs sm:text-sm text-[#616B66] mt-1 font-sans">
            {isTeacher 
              ? 'Organize student groups, assign specific examination papers, and enforce private cohort access boundaries.'
              : 'Browse your enrolled classrooms and access examinations assigned exclusively to your student cohorts.'
            }
          </p>
        </div>

        {isTeacher && (
          <Button variant="primary" onClick={() => setCreateModalOpen(true)} icon={Plus}>
            Create Class
          </Button>
        )}
      </div>

      {/* Search & Controls */}
      <div className="flex items-center gap-3 max-w-md">
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#969E99]" />
          <input 
            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-[#E7E4DC] text-xs sm:text-sm bg-white focus:border-[#16382C] outline-none transition-colors" 
            placeholder={isTeacher ? "Search classrooms by name or description…" : "Search your classes…"}
            value={searchQuery} 
            onChange={(e) => setSearchQuery(e.target.value)} 
          />
        </div>
        <Button variant="outline" size="sm" onClick={fetchClasses} icon={RefreshCw} title="Refresh classes" />
      </div>

      {/* Classrooms Grid */}
      <ClassroomGrid
        classes={classes}
        filteredClasses={filteredClasses}
        handleDeleteClass={handleDeleteClass}
        handleOpenClass={handleOpenClass}
        isTeacher={isTeacher}
        loading={loading}
        setCreateModalOpen={setCreateModalOpen}
      />

      {/* Detail Drawer / Modal for Selected Classroom */}
      {selectedClass && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4 sm:p-6 animate-fade-in">
          <div className="bg-white rounded-3xl max-w-3xl w-full max-h-[90vh] flex flex-col shadow-2xl border border-[#E7E4DC] overflow-hidden">
            {/* Modal Header */}
            <div className="px-6 sm:px-8 py-5 border-b border-[#E7E4DC] flex items-center justify-between bg-[#FAF8F5]">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-[#E8EFE9] text-[#16382C] flex items-center justify-center font-serif font-bold">
                  <GraduationCap size={20} />
                </div>
                <div>
                  <h2 className="font-serif text-xl sm:text-2xl font-normal text-[#1C2421]">
                    {selectedClass.name}
                  </h2>
                  <p className="text-xs text-[#616B66] line-clamp-1">
                    {selectedClass.description || 'Academic cohort'}
                  </p>
                </div>
              </div>

              <button
                onClick={handleCloseClass}
                className="w-8 h-8 rounded-full hover:bg-[#E7E4DC] flex items-center justify-center text-[#616B66] hover:text-[#1C2421] transition-colors cursor-pointer"
              >
                <X size={18} />
              </button>
            </div>

            {/* Tabs for Teacher: Students vs Exams */}
            {isTeacher && (
              <div className="flex border-b border-[#E7E4DC] px-6 sm:px-8 bg-white">
                <button
                  onClick={() => setClassTab('students')}
                  className={`py-3 px-4 text-xs font-semibold border-b-2 transition-colors cursor-pointer ${
                    classTab === 'students' 
                      ? 'border-[#16382C] text-[#16382C]' 
                      : 'border-transparent text-[#616B66] hover:text-[#1C2421]'
                  }`}
                >
                  Enrolled Students ({enrolledStudents.length})
                </button>
                <button
                  onClick={() => setClassTab('exams')}
                  className={`py-3 px-4 text-xs font-semibold border-b-2 transition-colors cursor-pointer ${
                    classTab === 'exams' 
                      ? 'border-[#16382C] text-[#16382C]' 
                      : 'border-transparent text-[#616B66] hover:text-[#1C2421]'
                  }`}
                >
                  Assigned Exams ({classExams.length})
                </button>
              </div>
            )}

            {/* Modal Body */}
            <div className="p-6 sm:p-8 overflow-y-auto flex-1 space-y-6">
              {/* TAB 1: Enrolled Students (Teacher Only) */}
              <StudentsTab
                addingStudent={addingStudent}
                availableStudents={availableStudents}
                classTab={classTab}
                enrolledStudents={enrolledStudents}
                handleEnrollStudent={handleEnrollStudent}
                handleRemoveStudent={handleRemoveStudent}
                isTeacher={isTeacher}
                loadingStudents={loadingStudents}
                selectedStudentToAdd={selectedStudentToAdd}
                setSelectedStudentToAdd={setSelectedStudentToAdd}
                unEnrolledStudents={unEnrolledStudents}
              />

              {/* TAB 2: Assigned Exams (Teacher & Student) */}
              <ExamsTab
                assigningExam={assigningExam}
                assignmentDueDate={assignmentDueDate}
                classExams={classExams}
                classTab={classTab}
                exams={exams}
                handleAssignExam={handleAssignExam}
                handleCloseClass={handleCloseClass}
                handleUnassignExam={handleUnassignExam}
                isTeacher={isTeacher}
                loadingClassExams={loadingClassExams}
                onStartExam={onStartExam}
                onViewExam={onViewExam}
                selectedExamToAssign={selectedExamToAssign}
                setAssignmentDueDate={setAssignmentDueDate}
                setSelectedExamToAssign={setSelectedExamToAssign}
                unAssignedExams={unAssignedExams}
              />
            </div>

            {/* Modal Footer */}
            <div className="px-6 sm:px-8 py-4 border-t border-[#E7E4DC] bg-[#FAF8F5] flex justify-end">
              <Button variant="outline" size="sm" onClick={handleCloseClass}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Teacher: Create Classroom Modal */}
      <CreateClassModal
        createModalOpen={createModalOpen}
        creating={creating}
        handleCreateClass={handleCreateClass}
        newClassDesc={newClassDesc}
        newClassName={newClassName}
        setCreateModalOpen={setCreateModalOpen}
        setNewClassDesc={setNewClassDesc}
        setNewClassName={setNewClassName}
      />
    </div>
  );
}
