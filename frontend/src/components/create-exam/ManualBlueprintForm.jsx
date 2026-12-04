import { Compass } from 'lucide-react';
import { Badge } from '../ui';

export default function ManualBlueprintForm({ config, patternProfiles, selectedPatternId, setConfig, setSelectedPatternId }) {
  return (
    <>
      <div className="space-y-4 pt-2 border-t border-[#E7E4DC]">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-serif text-lg font-medium text-[#1C2421]">
              Manual Configuration & Blueprint Overrides
            </h3>
            <p className="text-xs text-[#616B66] mt-0.5 font-sans">
              Review and adjust explicit subject, time, mark, and distribution values.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Exam Title
            </label>
            <input
              type="text"
              value={config.title}
              onChange={(e) => setConfig({ ...config, title: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Subject
            </label>
            <input
              type="text"
              value={config.subject}
              onChange={(e) => setConfig({ ...config, subject: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Multiple Choice (MCQ)
            </label>
            <input
              type="number"
              min="0"
              max="15"
              value={config.num_mcq}
              onChange={(e) => setConfig({ ...config, num_mcq: Number(e.target.value) })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
            <span className="text-[11px] text-[#969E99]">2 marks each</span>
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Fill in the Blanks
            </label>
            <input
              type="number"
              min="0"
              max="15"
              value={config.num_fill_blanks}
              onChange={(e) => setConfig({ ...config, num_fill_blanks: Number(e.target.value) })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
            <span className="text-[11px] text-[#969E99]">3 marks each</span>
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Subjective Questions
            </label>
            <input
              type="number"
              min="0"
              max="15"
              value={config.num_subjective}
              onChange={(e) => setConfig({ ...config, num_subjective: Number(e.target.value) })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
            <span className="text-[11px] text-[#969E99]">5 marks each</span>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Evaluation Strictness
            </label>
            <select
              value={config.difficulty}
              onChange={(e) => setConfig({ ...config, difficulty: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            >
              <option value="easy">Easy (Generous partial credit)</option>
              <option value="medium">Medium (Standard academic rubric)</option>
              <option value="hard">Hard (Strict terminology & proofs)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Total Marks Target
            </label>
            <input
              type="number"
              value={config.total_marks}
              onChange={(e) => setConfig({ ...config, total_marks: Number(e.target.value) })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Duration (Minutes)
            </label>
            <input
              type="number"
              value={config.duration}
              onChange={(e) => setConfig({ ...config, duration: Number(e.target.value) })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wider text-[#969E99] font-medium mb-1 font-sans">
              Attempts Allowed
            </label>
            <input
              type="number"
              min={1}
              max={20}
              value={config.max_attempts}
              onChange={(e) => setConfig({ ...config, max_attempts: Math.max(1, Number(e.target.value) || 1) })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#E7E4DC] text-sm bg-[#FAF8F5] focus:bg-white focus:border-[#16382C] outline-none"
            />
          </div>
        </div>

        {/* Phase 2: University Pattern Selection */}
        {patternProfiles.length > 0 && (
          <div className="p-4 rounded-2xl bg-[#FAF8F5] border border-[#E7E4DC] space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Compass size={15} className="text-[#16382C]" />
                <span className="text-xs font-semibold text-[#1C2421]">
                  Apply University Exam Pattern (Phase 2, Optional)
                </span>
              </div>
              {selectedPatternId && (
                <Badge tone="emerald">Pattern Profile Active</Badge>
              )}
            </div>
            <select
              value={selectedPatternId}
              onChange={(e) => setSelectedPatternId(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-xl border border-[#E7E4DC] bg-white text-[#1C2421] outline-none"
            >
              <option value="">None (Standard Academic Distribution)</option>
              {patternProfiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.university} — {p.subject} ({p.paper_count} previous paper{p.paper_count > 1 ? 's' : ''} analyzed)
                </option>
              ))}
            </select>
            <p className="text-[11px] text-[#969E99]">
              Emulates this university's typical cognitive weightage, theory-to-problem ratio, and archetypes while adhering to your requirements.
            </p>
          </div>
        )}
      </div>
    </>
  );
}
