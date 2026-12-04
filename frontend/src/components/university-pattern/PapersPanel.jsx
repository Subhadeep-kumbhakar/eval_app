import { FileText, Trash2, Loader2, Brain } from 'lucide-react';

export default function PapersPanel({ analyzing, handleDeletePaper, handleStartAnalysis, loadingPapers, papers, taskMessage, taskProgress }) {
  return (
    <>
      <div className="bg-white border border-[#E7E4DC] rounded-3xl p-6 sm:p-8 shadow-xs space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h3 className="font-serif text-xl font-medium text-[#1C2421]">
              2. Uploaded Paper Repository ({papers.length})
            </h3>
            <p className="text-xs text-[#616B66]">
              Select papers and run AI analysis to extract recurring topic frequencies, archetypes, and section conventions.
            </p>
          </div>

          <button
            type="button"
            onClick={handleStartAnalysis}
            disabled={analyzing || papers.length === 0}
            className="bg-[#E05D38] hover:bg-[#C94B27] text-white px-6 py-2.5 rounded-xl font-medium text-xs sm:text-sm flex items-center justify-center gap-2 cursor-pointer transition-colors shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {analyzing ? (
              <>
                <Loader2 size={15} className="animate-spin" />
                <span>Analyzing Patterns…</span>
              </>
            ) : (
              <>
                <Brain size={15} />
                <span>Analyze University Pattern</span>
              </>
            )}
          </button>
        </div>

        {/* Live Analysis Progress */}
        {analyzing && (
          <div className="p-4 rounded-2xl bg-[#FAF8F5] border border-[#E7E4DC] space-y-2 animate-fadeIn">
            <div className="flex items-center justify-between text-xs font-medium">
              <span className="text-[#16382C] flex items-center gap-1.5">
                <Loader2 size={13} className="animate-spin text-[#E05D38]" />
                {taskMessage || 'Analyzing paper questions and cognitive distribution...'}
              </span>
              <span className="text-[#616B66] font-bold">{taskProgress}%</span>
            </div>
            <div className="w-full bg-[#E7E4DC] h-2 rounded-full overflow-hidden">
              <div
                className="bg-[#16382C] h-full transition-all duration-300 rounded-full"
                style={{ width: `${taskProgress}%` }}
              />
            </div>
          </div>
        )}

        {/* Papers List */}
        {loadingPapers ? (
          <div className="py-8 text-center text-xs text-[#969E99]">Loading uploaded papers…</div>
        ) : papers.length === 0 ? (
          <div className="py-10 text-center border border-dashed border-[#E7E4DC] rounded-2xl bg-[#FAF8F5]/50 space-y-2">
            <FileText size={24} className="mx-auto text-[#969E99]" />
            <p className="text-xs text-[#616B66] font-medium">No previous papers uploaded yet.</p>
            <p className="text-[11px] text-[#969E99]">Upload 1 or more university papers above to generate a pattern profile.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {papers.map((paper) => (
              <div
                key={paper.id}
                className="p-4 rounded-2xl border border-[#E7E4DC] bg-[#FAF8F5] flex flex-col justify-between space-y-3 shadow-xs hover:border-[#16382C]/40 transition-colors"
              >
                <div className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] px-2 py-0.5 rounded-md bg-white border border-[#E7E4DC] text-[#16382C] font-semibold">
                      {paper.year || 'Unknown Year'} · {paper.exam_type}
                    </span>
                    <span
                      className={`text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full font-bold ${
                        paper.status === 'ANALYZED'
                          ? 'bg-emerald-100 text-emerald-800'
                          : paper.status === 'ANALYZING'
                          ? 'bg-blue-100 text-blue-800 animate-pulse'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {paper.status}
                    </span>
                  </div>
                  <h4 className="font-serif text-sm font-medium text-[#1C2421] line-clamp-1 pt-1">
                    {paper.title}
                  </h4>
                  <p className="text-xs text-[#616B66]">
                    {paper.university} · {paper.subject} {paper.semester && `(${paper.semester})`}
                  </p>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-[#E7E4DC]/80 text-xs">
                  <span className="text-[11px] text-[#969E99] truncate max-w-[170px]" title={paper.filename}>
                    📄 {paper.filename}
                  </span>
                  <button
                    type="button"
                    onClick={() => handleDeletePaper(paper.id, paper.title)}
                    className="text-rose-600 hover:text-rose-800 p-1.5 rounded-lg hover:bg-rose-50 transition-colors cursor-pointer"
                    title="Delete paper"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
