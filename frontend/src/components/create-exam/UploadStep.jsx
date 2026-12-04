import { Upload, FileText, ChevronRight } from 'lucide-react';

export default function UploadStep({ dragOver, file, handleFileDrop, handleFileSelect, setDragOver, setFile, setStep, step, toast }) {
  return (
    <>
      {step === 0 && (
        <div className="bg-white border border-[#E7E4DC] rounded-3xl p-8 sm:p-10 space-y-6 shadow-sm">
          <div>
            <h2 className="font-serif text-2xl font-normal text-[#1C2421]">
              1. Upload Course Material
            </h2>
            <p className="text-xs text-[#616B66] mt-1 font-sans">
              Provide textbook chapters, lecture slides, or syllabus notes in PDF format.
            </p>
          </div>

          <div
            onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleFileDrop}
            className={`border-2 border-dashed rounded-2xl p-10 text-center transition-all cursor-pointer ${
              dragOver ? 'border-[#16382C] bg-[#E8EFE9]/40' : 'border-[#E7E4DC] bg-[#FAF8F5] hover:border-[#969E99]'
            }`}
            onClick={() => document.getElementById('pdf-file-input')?.click()}
          >
            <input
              type="file"
              id="pdf-file-input"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={handleFileSelect}
            />
            <div className="w-12 h-12 rounded-2xl bg-white border border-[#E7E4DC] flex items-center justify-center mx-auto text-[#16382C] shadow-sm mb-4">
              <Upload size={22} />
            </div>
            <h3 className="font-serif text-lg text-[#1C2421] font-medium">
              {file ? file.name : 'Click to select or drop your course PDF here'}
            </h3>
            <p className="text-xs text-[#969E99] mt-1 font-sans">
              {file ? `${(file.size / 1024 / 1024).toFixed(2)} MB · Ready for AI extraction` : 'PDF files up to 25MB supported'}
            </p>
          </div>

          {file && (
            <div className="p-4 rounded-xl bg-[#E8EFE9] text-[#16382C] flex items-center justify-between text-xs font-medium">
              <div className="flex items-center gap-2">
                <FileText size={16} />
                <span>Selected: <strong>{file.name}</strong></span>
              </div>
              <button
                onClick={(e) => { e.stopPropagation(); setFile(null); }}
                className="text-rose-700 hover:text-rose-900 cursor-pointer"
              >
                Remove
              </button>
            </div>
          )}

          <div className="pt-4 border-t border-[#F5F2EA] flex justify-end">
            <button
              onClick={() => {
                if (!file) {
                  toast.push('Please upload a PDF file first', 'error');
                  return;
                }
                setStep(1);
              }}
              className="bg-[#16382C] hover:bg-[#112E24] text-white px-6 py-3 rounded-xl font-medium text-xs sm:text-sm flex items-center gap-2 cursor-pointer transition-colors"
            >
              <span>Next: Configure Blueprint</span>
              <ChevronRight size={15} />
            </button>
          </div>
        </div>
      )}
    </>
  );
}
