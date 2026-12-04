import { Upload, Loader2 } from 'lucide-react';

export default function PaperUploadCard({ handleUpload, setUploadExamType, setUploadFile, setUploadSemester, setUploadSubject, setUploadUniversity, setUploadYear, uploadExamType, uploadFile, uploadSemester, uploadSubject, uploadUniversity, uploadYear, uploading }) {
  return (
    <>
      <div className="bg-white border border-[#E7E4DC] rounded-3xl p-6 sm:p-8 shadow-xs space-y-6">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-[#16382C] text-white flex items-center justify-center shadow-xs">
            <Upload size={16} className="text-[#E05D38]" />
          </div>
          <div>
            <h3 className="font-serif text-xl font-medium text-[#1C2421]">
              1. Upload Previous University Exam Papers
            </h3>
            <p className="text-xs text-[#616B66]">
              Upload past semester papers (PDF). AI will learn question archetypes, mark weightages, and section patterns without copying questions.
            </p>
          </div>
        </div>

        <form onSubmit={handleUpload} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
            <div>
              <label className="block text-[11px] uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
                Subject Name *
              </label>
              <input
                type="text"
                required
                value={uploadSubject}
                onChange={(e) => setUploadSubject(e.target.value)}
                placeholder="e.g. Theory of Computation"
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E7E4DC] bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
                University *
              </label>
              <input
                type="text"
                required
                value={uploadUniversity}
                onChange={(e) => setUploadUniversity(e.target.value)}
                placeholder="e.g. Anna University"
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E7E4DC] bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
                Semester
              </label>
              <input
                type="text"
                value={uploadSemester}
                onChange={(e) => setUploadSemester(e.target.value)}
                placeholder="e.g. Semester 5"
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E7E4DC] bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
                Year
              </label>
              <input
                type="number"
                min="1990"
                max="2030"
                value={uploadYear}
                onChange={(e) => setUploadYear(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E7E4DC] bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
                Exam Type
              </label>
              <select
                value={uploadExamType}
                onChange={(e) => setUploadExamType(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E7E4DC] bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
              >
                <option value="Final">End-Semester / Final</option>
                <option value="Midterm">Midterm / Internal</option>
                <option value="Supplementary">Supplementary / Arrear</option>
                <option value="Model">Model Question Paper</option>
              </select>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-3 pt-2">
            <div className="flex-1 w-full">
              <input
                id="paper-pdf-file"
                type="file"
                accept=".pdf"
                onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                className="block w-full text-xs text-[#616B66] file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-[#E8EFE9] file:text-[#16382C] hover:file:bg-[#d6e3d8] file:cursor-pointer cursor-pointer border border-[#E7E4DC] rounded-xl p-1 bg-[#FAF8F5]"
              />
            </div>
            <button
              type="submit"
              disabled={uploading || !uploadFile}
              className="w-full sm:w-auto bg-[#16382C] hover:bg-[#112E24] text-white px-5 py-2.5 rounded-xl font-medium text-xs flex items-center justify-center gap-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed shadow-xs whitespace-nowrap"
            >
              {uploading ? (
                <>
                  <Loader2 size={14} className="animate-spin text-[#E05D38]" />
                  <span>Uploading PDF…</span>
                </>
              ) : (
                <>
                  <Upload size={14} className="text-[#E05D38]" />
                  <span>Upload Paper</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </>
  );
}
