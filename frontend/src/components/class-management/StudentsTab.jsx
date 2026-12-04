import { UserPlus, UserMinus } from 'lucide-react';
import { Button, Skeleton } from '../ui';

export default function StudentsTab({ addingStudent, availableStudents, classTab, enrolledStudents, handleEnrollStudent, handleRemoveStudent, isTeacher, loadingStudents, selectedStudentToAdd, setSelectedStudentToAdd, unEnrolledStudents }) {
  return (
    <>
      {isTeacher && classTab === 'students' && (
        <div className="space-y-6">
          {/* Enroll New Student Card */}
          <div className="p-4 rounded-2xl bg-[#FAF8F5] border border-[#E7E4DC] space-y-3">
            <h4 className="text-xs uppercase font-bold tracking-wider text-[#16382C] flex items-center gap-2">
              <UserPlus size={14} />
              <span>Enroll Student into Cohort</span>
            </h4>

            {unEnrolledStudents.length === 0 ? (
              <p className="text-xs text-[#969E99]">
                {availableStudents.length === 0 
                  ? 'No registered students found in the database. When students register, they will appear here.'
                  : 'All registered students are already enrolled in this classroom.'}
              </p>
            ) : (
              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
                <select
                  className="flex-1 px-3 py-2 rounded-xl border border-[#E7E4DC] bg-white text-xs text-[#1C2421] focus:border-[#16382C] outline-none"
                  value={selectedStudentToAdd}
                  onChange={(e) => setSelectedStudentToAdd(e.target.value)}
                >
                  <option value="">-- Select student to enroll --</option>
                  {unEnrolledStudents.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.email}) · Roll: {s.roll_number}
                    </option>
                  ))}
                </select>
                <Button
                  variant="primary"
                  size="sm"
                  disabled={!selectedStudentToAdd}
                  loading={addingStudent}
                  onClick={handleEnrollStudent}
                  icon={UserPlus}
                >
                  Enroll Student
                </Button>
              </div>
            )}
          </div>

          {/* Enrolled Students Roster */}
          <div>
            <h4 className="text-xs uppercase font-bold tracking-wider text-[#969E99] mb-3">
              Current Enrolled Roster
            </h4>

            {loadingStudents ? (
              <div className="space-y-2">
                {[0, 1, 2].map((i) => <Skeleton key={i} className="h-14 rounded-xl" />)}
              </div>
            ) : enrolledStudents.length === 0 ? (
              <div className="p-8 text-center border border-dashed border-[#E7E4DC] rounded-2xl text-xs text-[#969E99]">
                No students enrolled in this classroom yet. Use the selector above to enroll students.
              </div>
            ) : (
              <div className="space-y-2">
                {enrolledStudents.map((st) => (
                  <div 
                    key={st.id}
                    className="p-3.5 rounded-xl border border-[#E7E4DC] bg-white hover:bg-[#FAF8F5] flex items-center justify-between transition-colors text-xs"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-[#E8EFE9] text-[#16382C] font-bold flex items-center justify-center">
                        {st.name?.charAt(0).toUpperCase()}
                      </div>
                      <div>
                        <div className="font-semibold text-[#1C2421]">{st.name}</div>
                        <div className="text-[11px] text-[#969E99]">
                          {st.email} · Roll: {st.roll_number}
                        </div>
                      </div>
                    </div>

                    <button
                      onClick={() => handleRemoveStudent(st.id, st.name)}
                      className="text-rose-600 hover:text-rose-800 p-1.5 hover:bg-rose-50 rounded-lg transition-colors cursor-pointer text-xs flex items-center gap-1 font-medium"
                      title="Remove student"
                    >
                      <UserMinus size={14} />
                      <span className="hidden sm:inline">Remove</span>
                    </button>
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
