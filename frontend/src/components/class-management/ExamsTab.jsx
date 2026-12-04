import { Plus, Trash2, ArrowRight, FileText } from 'lucide-react';
import { Badge, Button, Skeleton } from '../ui';

export default function ExamsTab({ assigningExam, assignmentDueDate, classExams, classTab, exams, handleAssignExam, handleCloseClass, handleUnassignExam, isTeacher, loadingClassExams, onStartExam, onViewExam, selectedExamToAssign, setAssignmentDueDate, setSelectedExamToAssign, unAssignedExams }) {
  return (
    <>
      {(!isTeacher || classTab === 'exams') && (
        <div className="space-y-6">
          {/* Teacher: Assign New Exam Form */}
          {isTeacher && (
            <div className="p-4 rounded-2xl bg-[#FAF8F5] border border-[#E7E4DC] space-y-3">
              <h4 className="text-xs uppercase font-bold tracking-wider text-[#16382C] flex items-center gap-2">
                <FileText size={14} />
                <span>Assign Exam to This Cohort</span>
              </h4>

              {unAssignedExams.length === 0 ? (
                <p className="text-xs text-[#969E99]">
                  {exams.length === 0 
                    ? 'You have not created any exams yet. Create an exam in Examination Studio first.'
                    : 'All of your created exams are already assigned to this classroom.'}
                </p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-12 gap-2">
                  <div className="sm:col-span-6">
                    <select
                      className="w-full px-3 py-2 rounded-xl border border-[#E7E4DC] bg-white text-xs text-[#1C2421] focus:border-[#16382C] outline-none"
                      value={selectedExamToAssign}
                      onChange={(e) => setSelectedExamToAssign(e.target.value)}
                    >
                      <option value="">-- Select exam to assign --</option>
                      {unAssignedExams.map((ex) => (
                        <option key={ex.id} value={ex.id}>
                          {ex.title} ({ex.total_marks} marks)
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="sm:col-span-3">
                    <input 
                      type="datetime-local"
                      className="w-full px-3 py-2 rounded-xl border border-[#E7E4DC] bg-white text-xs text-[#1C2421] focus:border-[#16382C] outline-none"
                      value={assignmentDueDate}
                      onChange={(e) => setAssignmentDueDate(e.target.value)}
                      title="Optional Due Date"
                    />
                  </div>

                  <div className="sm:col-span-3">
                    <Button
                      variant="primary"
                      size="sm"
                      className="w-full"
                      disabled={!selectedExamToAssign}
                      loading={assigningExam}
                      onClick={handleAssignExam}
                      icon={Plus}
                    >
                      Assign Exam
                    </Button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* List of Assigned Exams */}
          <div>
            <h4 className="text-xs uppercase font-bold tracking-wider text-[#969E99] mb-3">
              Active Assigned Exams
            </h4>

            {loadingClassExams ? (
              <div className="space-y-2">
                {[0, 1, 2].map((i) => <Skeleton key={i} className="h-16 rounded-xl" />)}
              </div>
            ) : classExams.length === 0 ? (
              <div className="p-8 text-center border border-dashed border-[#E7E4DC] rounded-2xl text-xs text-[#969E99]">
                {isTeacher 
                  ? 'No examinations assigned to this classroom yet. Use the assignment bar above to grant cohort access.'
                  : 'No examinations currently assigned to this classroom.'}
              </div>
            ) : (
              <div className="space-y-3">
                {classExams.map((exam) => (
                  <div 
                    key={exam.id}
                    className="p-4 rounded-xl border border-[#E7E4DC] bg-white hover:bg-[#FAF8F5] flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-serif font-bold text-sm text-[#1C2421]">
                          {exam.title}
                        </span>
                        <Badge tone="sage">{exam.total_marks || 20} Marks</Badge>
                        <Badge tone="neutral">{exam.questions?.length || 0} Questions</Badge>
                      </div>
                      <p className="text-xs text-[#616B66]">
                        Strictness: <strong className="capitalize">{exam.evaluation_strictness || 'Medium'}</strong>
                      </p>
                    </div>

                    <div className="flex items-center gap-2 self-end sm:self-center">
                      {!isTeacher ? (
                        <Button
                          variant="primary"
                          size="sm"
                          onClick={() => {
                            handleCloseClass();
                            if (onStartExam) onStartExam(exam);
                          }}
                          icon={ArrowRight}
                        >
                          Take Exam
                        </Button>
                      ) : (
                        <>
                          <button
                            onClick={() => {
                              handleCloseClass();
                              if (onViewExam) onViewExam(exam);
                            }}
                            className="px-3 py-1.5 rounded-lg border border-[#E7E4DC] text-xs font-semibold text-[#16382C] hover:bg-white cursor-pointer"
                          >
                            View Paper
                          </button>
                          <button
                            onClick={() => handleUnassignExam(exam.id, exam.title)}
                            className="p-1.5 rounded-lg text-rose-600 hover:text-rose-800 hover:bg-rose-50 transition-colors cursor-pointer text-xs"
                            title="Unassign exam from class"
                          >
                            <Trash2 size={15} />
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}
