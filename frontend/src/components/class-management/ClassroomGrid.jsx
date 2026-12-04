import { Plus, GraduationCap, Trash2, ArrowRight } from 'lucide-react';
import { Card, Badge, Button, EmptyState, Skeleton } from '../ui';

export default function ClassroomGrid({ classes, filteredClasses, handleDeleteClass, handleOpenClass, isTeacher, loading, setCreateModalOpen }) {
  return (
    <>
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {[0, 1, 2].map((i) => <Skeleton key={i} className="h-48 rounded-2xl" />)}
        </div>
      ) : filteredClasses.length === 0 ? (
        <Card>
          <EmptyState
            icon={GraduationCap}
            title={classes.length ? 'No classrooms match your search' : isTeacher ? 'No classrooms created yet' : 'You are not enrolled in any classes yet'}
            description={
              classes.length 
                ? 'Try searching with a different keyword.' 
                : isTeacher 
                ? 'Create your first classroom cohort, enroll students, and assign tailored examination papers.' 
                : 'Your teachers will enroll you into their subject cohorts so you can access assigned exams.'
            }
            action={isTeacher && classes.length === 0 ? (
              <Button variant="primary" onClick={() => setCreateModalOpen(true)} icon={Plus}>
                Create First Class
              </Button>
            ) : null}
          />
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {filteredClasses.map((cls, idx) => (
            <div 
              key={cls.id}
              className="bg-white border border-[#E7E4DC] hover:border-[#D8D4C8] rounded-2xl p-6 transition-all duration-200 hover:shadow-sm flex flex-col justify-between group"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="font-serif text-2xl font-bold text-[#16382C]">
                    {String(idx + 1).padStart(2, '0')}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <Badge tone="sage">{cls.student_count || 0} Students</Badge>
                    <Badge tone="neutral">{cls.exam_count || 0} Exams</Badge>
                  </div>
                </div>

                <h3 className="font-serif text-lg font-medium text-[#1C2421] leading-snug line-clamp-1 group-hover:text-[#16382C] transition-colors">
                  {cls.name}
                </h3>

                <p className="text-xs text-[#616B66] mt-2 line-clamp-2 min-h-[32px]">
                  {cls.description || 'Dedicated academic cohort for exam evaluation and student assessment.'}
                </p>
              </div>

              <div className="pt-4 mt-5 border-t border-[#F5F2EA] flex items-center justify-between">
                <button
                  onClick={() => handleOpenClass(cls)}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#16382C] hover:underline cursor-pointer"
                >
                  <span>{isTeacher ? 'Manage Class' : 'View Assigned Exams'}</span>
                  <ArrowRight size={13} />
                </button>

                {isTeacher && (
                  <button
                    onClick={() => handleDeleteClass(cls.id, cls.name)}
                    className="text-xs text-rose-600 hover:text-rose-800 p-1.5 hover:bg-rose-50 rounded-lg transition-colors cursor-pointer"
                    title="Delete classroom"
                  >
                    <Trash2 size={15} />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
