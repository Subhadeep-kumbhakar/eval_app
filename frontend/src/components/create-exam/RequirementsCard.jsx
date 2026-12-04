import { Sparkles, Loader2 } from 'lucide-react';

export default function RequirementsCard({ handleParseRequirements, naturalRequirements, parsingRequirements, setNaturalRequirements }) {
  return (
    <>
      <div className="bg-[#FAF8F5] border border-[#E7E4DC] rounded-2xl p-6 sm:p-7 space-y-4 shadow-xs">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-[#16382C] text-white flex items-center justify-center shadow-xs">
                <Sparkles size={15} className="text-[#E05D38]" />
              </div>
              <h3 className="font-serif text-lg font-medium text-[#1C2421]">
                Natural-Language Exam Requirements
              </h3>
            </div>
            <p className="text-xs text-[#616B66] mt-1">
              Instruct the AI on topics, difficulty, question types (e.g. construction, conversion, ambiguity, MCQ), and university exam style.
            </p>
          </div>
        </div>

        <div>
          <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1.5 font-sans">
            Exam Requirements
          </label>
          <textarea
            rows={5}
            value={naturalRequirements}
            onChange={(e) => setNaturalRequirements(e.target.value)}
            placeholder={`Example:\n"Create a difficult university-style Theory of Computation paper.\nGive 2 DFA questions, one should be a construction problem.\nGive one difficult NFA to DFA conversion question.\nInclude a 10-mark CFG ambiguity problem.\nAvoid direct definition questions."`}
            className="w-full px-4 py-3 rounded-xl border border-[#E7E4DC] text-sm bg-white focus:border-[#16382C] outline-none font-sans placeholder:text-[#969E99]/70 leading-relaxed resize-y shadow-xs"
          />
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
          <span className="text-[11px] text-[#969E99] italic">
            AI will understand and structure requirements into an intermediate blueprint without generating questions yet.
          </span>
          <button
            type="button"
            onClick={handleParseRequirements}
            disabled={parsingRequirements || !naturalRequirements.trim()}
            className="bg-[#16382C] hover:bg-[#112E24] text-white px-5 py-2.5 rounded-xl font-medium text-xs sm:text-sm flex items-center justify-center gap-2 cursor-pointer transition-colors shadow-sm disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap"
          >
            {parsingRequirements ? (
              <>
                <Loader2 size={15} className="animate-spin text-[#E05D38]" />
                <span>Analyzing Requirements…</span>
              </>
            ) : (
              <>
                <Sparkles size={15} className="text-[#E05D38]" />
                <span>Understand Requirements</span>
              </>
            )}
          </button>
        </div>
      </div>
    </>
  );
}
