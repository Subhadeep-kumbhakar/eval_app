import { X } from 'lucide-react';
import { Button } from '../ui';

export default function CreateClassModal({ createModalOpen, creating, handleCreateClass, newClassDesc, newClassName, setCreateModalOpen, setNewClassDesc, setNewClassName }) {
  return (
    <>
      {createModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4 animate-fade-in">
          <div className="bg-white rounded-3xl max-w-md w-full p-6 sm:p-8 shadow-2xl border border-[#E7E4DC] space-y-5">
            <div className="flex items-center justify-between border-b border-[#F5F2EA] pb-3">
              <h3 className="font-serif text-2xl font-normal text-[#1C2421]">
                Create New Classroom
              </h3>
              <button
                onClick={() => setCreateModalOpen(false)}
                className="w-7 h-7 rounded-full hover:bg-[#E7E4DC] flex items-center justify-center text-[#616B66] cursor-pointer"
              >
                <X size={16} />
              </button>
            </div>

            <form onSubmit={handleCreateClass} className="space-y-4 text-xs font-sans">
              <div>
                <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1">
                  Classroom Name *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Class 12 Physics - Batch A"
                  value={newClassName}
                  onChange={(e) => setNewClassName(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
                />
              </div>

              <div>
                <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1">
                  Description / Cohort Details
                </label>
                <textarea
                  rows={3}
                  placeholder="e.g. Physics students preparing for CBSE Term 2 exams"
                  value={newClassDesc}
                  onChange={(e) => setNewClassDesc(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none resize-none"
                />
              </div>

              <div className="pt-3 flex items-center justify-end gap-2 border-t border-[#F5F2EA]">
                <Button variant="outline" size="sm" type="button" onClick={() => setCreateModalOpen(false)}>
                  Cancel
                </Button>
                <Button variant="primary" size="sm" type="submit" loading={creating}>
                  Create Classroom
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
