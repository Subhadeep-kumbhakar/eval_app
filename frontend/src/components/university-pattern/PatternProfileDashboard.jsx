import { Award, BarChart2, Layers, Brain, Sliders } from 'lucide-react';
import { Badge } from '../ui';

export default function PatternProfileDashboard({ profData, profiles, selectedProfile, setSelectedProfile }) {
  return (
    <>
      {selectedProfile && (
        <div className="bg-[#FAF8F5] border-2 border-[#16382C]/20 rounded-3xl p-6 sm:p-9 space-y-8 animate-fadeIn">
          {/* Dashboard Header */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#E7E4DC] pb-5">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs uppercase tracking-widest text-[#16382C] font-semibold">
                  Synthesized University Profile
                </span>
                <Badge tone="sage">{selectedProfile.paper_count} Paper(s) Synthesized</Badge>
              </div>
              <h2 className="font-serif text-2xl sm:text-3xl font-medium text-[#1C2421] mt-0.5">
                {selectedProfile.university} — {selectedProfile.subject}
              </h2>
              <p className="text-xs text-[#616B66] mt-0.5">
                Abstracted exam intelligence based on empirical analysis of previous semester papers.
              </p>
            </div>

            {profiles.length > 1 && (
              <div className="flex items-center gap-2">
                <label className="text-xs text-[#969E99] font-medium font-sans">Switch Profile:</label>
                <select
                  value={selectedProfile.id}
                  onChange={(e) => {
                    const found = profiles.find((p) => p.id === Number(e.target.value));
                    if (found) setSelectedProfile(found);
                  }}
                  className="px-3 py-1.5 text-xs rounded-xl border border-[#E7E4DC] bg-white outline-none font-medium text-[#1C2421]"
                >
                  {profiles.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.university} - {p.subject}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {/* Key Metric Highlights */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
            <div className="p-4 rounded-2xl bg-white border border-[#E7E4DC] shadow-xs space-y-1">
              <span className="text-[11px] uppercase tracking-wider text-[#969E99] font-medium">
                Typical Total Marks
              </span>
              <div className="font-serif text-2xl sm:text-3xl text-[#16382C] font-normal">
                {profData.total_marks_typical || 100} <span className="text-xs text-[#616B66] font-sans">marks</span>
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white border border-[#E7E4DC] shadow-xs space-y-1">
              <span className="text-[11px] uppercase tracking-wider text-[#969E99] font-medium">
                Typical Duration
              </span>
              <div className="font-serif text-2xl sm:text-3xl text-[#16382C] font-normal">
                {profData.duration_minutes_typical || 180} <span className="text-xs text-[#616B66] font-sans">mins</span>
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white border border-[#E7E4DC] shadow-xs space-y-1">
              <span className="text-[11px] uppercase tracking-wider text-[#969E99] font-medium">
                Theory vs Problem-Solving
              </span>
              <div className="flex items-baseline gap-1 font-serif text-xl sm:text-2xl text-[#1C2421]">
                <span>{profData.theory_vs_problem_ratio?.theory_percentage ?? 50}%</span>
                <span className="text-xs text-[#969E99] font-sans">Theory</span>
                <span className="text-xs text-[#969E99]">/</span>
                <span>{profData.theory_vs_problem_ratio?.problem_solving_percentage ?? 50}%</span>
                <span className="text-xs text-[#969E99] font-sans">Prob</span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-[#E7E4DC] overflow-hidden flex">
                <div
                  className="bg-[#16382C] h-full"
                  style={{ width: `${profData.theory_vs_problem_ratio?.theory_percentage ?? 50}%` }}
                />
                <div
                  className="bg-[#E05D38] h-full"
                  style={{ width: `${profData.theory_vs_problem_ratio?.problem_solving_percentage ?? 50}%` }}
                />
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white border border-[#E7E4DC] shadow-xs space-y-1">
              <span className="text-[11px] uppercase tracking-wider text-[#969E99] font-medium">
                Exam Style Assessment
              </span>
              <div className="text-xs text-[#1C2421] font-medium line-clamp-2 leading-relaxed">
                {profData.overall_university_style || 'Balanced academic assessment with analytical depth.'}
              </div>
            </div>
          </div>

          {/* TOPIC FREQUENCY & RECURRING PATTERNS */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* 1. Topic Frequency Bar Graph */}
            <div className="bg-white border border-[#E7E4DC] rounded-2xl p-5 sm:p-6 space-y-4 shadow-xs">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <BarChart2 size={16} className="text-[#16382C]" />
                  <h4 className="font-serif text-base font-medium text-[#1C2421]">
                    Frequently Tested Topics
                  </h4>
                </div>
                <span className="text-[11px] text-[#969E99]">Ranked by occurrence</span>
              </div>

              <div className="space-y-3 pt-1">
                {(profData.frequently_asked_topics || []).slice(0, 7).map((item, idx) => (
                  <div key={idx} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-[#1C2421] truncate max-w-[240px]">
                        {idx + 1}. {item.topic}
                      </span>
                      <span className="text-[#616B66] font-semibold">
                        {item.count} question{item.count > 1 ? 's' : ''} ({item.total_marks} marks)
                      </span>
                    </div>
                    <div className="w-full bg-[#FAF8F5] border border-[#E7E4DC] h-2 rounded-full overflow-hidden">
                      <div
                        className="bg-[#16382C] h-full rounded-full transition-all duration-300"
                        style={{ width: `${Math.min(100, Math.max(10, item.percentage * 2.5))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* 2. Recurring Conceptual Patterns */}
            <div className="bg-white border border-[#E7E4DC] rounded-2xl p-5 sm:p-6 space-y-4 shadow-xs">
              <div className="flex items-center gap-2">
                <Brain size={16} className="text-[#E05D38]" />
                <h4 className="font-serif text-base font-medium text-[#1C2421]">
                  Recurring Conceptual Patterns
                </h4>
              </div>

              <div className="space-y-2.5 pt-1">
                {(Array.isArray(profData.recurring_conceptual_patterns) ? profData.recurring_conceptual_patterns : []).map((pattern, idx) => (
                  <div key={idx} className="p-3 rounded-xl bg-[#FAF8F5] border border-[#E7E4DC] flex items-start gap-2.5">
                    <span className="text-[#16382C] font-bold text-sm leading-none mt-0.5">✦</span>
                    <span className="text-xs text-[#1C2421] leading-relaxed font-medium">
                      {typeof pattern === 'object' ? (pattern?.pattern || pattern?.description || pattern?.title || JSON.stringify(pattern)) : String(pattern)}
                    </span>
                  </div>
                ))}

                {profData.internal_choice_patterns && (
                  <div className="p-3 rounded-xl bg-[#E8EFE9] border border-[#d6e3d8] flex items-start gap-2.5">
                    <span className="text-[#16382C] font-bold text-sm leading-none mt-0.5">ℹ</span>
                    <div className="text-xs text-[#16382C] leading-relaxed">
                      <strong>Internal Choice Rules: </strong>
                      {typeof profData.internal_choice_patterns === 'object' ? JSON.stringify(profData.internal_choice_patterns) : String(profData.internal_choice_patterns)}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* QUESTION TYPES & BLOOM'S TAXONOMY BREAKDOWN */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Question Types */}
            <div className="bg-white border border-[#E7E4DC] rounded-2xl p-5 space-y-3 shadow-xs">
              <div className="flex items-center gap-2">
                <Layers size={15} className="text-[#16382C]" />
                <h4 className="font-serif text-sm font-medium text-[#1C2421]">
                  Question Types
                </h4>
              </div>
              <div className="space-y-2 text-xs pt-1">
                {Object.entries(profData.question_type_distribution || {}).map(([type, pct]) => (
                  <div key={type} className="flex items-center justify-between py-1 border-b border-[#E7E4DC]/60 last:border-0">
                    <span className="capitalize text-[#616B66]">{type.replace('_', ' ')}</span>
                    <span className="font-bold text-[#1C2421]">{pct}%</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Cognitive Levels (Bloom) */}
            <div className="bg-white border border-[#E7E4DC] rounded-2xl p-5 space-y-3 shadow-xs">
              <div className="flex items-center gap-2">
                <Sliders size={15} className="text-[#16382C]" />
                <h4 className="font-serif text-sm font-medium text-[#1C2421]">
                  Bloom's Cognitive Levels
                </h4>
              </div>
              <div className="space-y-2 text-xs pt-1">
                {Object.entries(profData.cognitive_level_distribution || {}).map(([lvl, pct]) => (
                  <div key={lvl} className="flex items-center justify-between py-1 border-b border-[#E7E4DC]/60 last:border-0">
                    <span className="text-[#616B66]">{lvl}</span>
                    <span className="font-bold text-[#1C2421]">{pct}%</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Difficulty Proportions */}
            <div className="bg-white border border-[#E7E4DC] rounded-2xl p-5 space-y-3 shadow-xs">
              <div className="flex items-center gap-2">
                <Award size={15} className="text-[#16382C]" />
                <h4 className="font-serif text-sm font-medium text-[#1C2421]">
                  Difficulty Distribution
                </h4>
              </div>
              <div className="space-y-2 text-xs pt-1">
                {Object.entries(profData.difficulty_distribution || {}).map(([diff, pct]) => (
                  <div key={diff} className="flex items-center justify-between py-1 border-b border-[#E7E4DC]/60 last:border-0">
                    <span className="capitalize text-[#616B66]">{diff}</span>
                    <span className="font-bold text-[#1C2421]">{pct}%</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* TYPICAL SECTION STRUCTURE */}
          {profData.section_structure && profData.section_structure.length > 0 && (
            <div className="bg-white border border-[#E7E4DC] rounded-2xl p-5 sm:p-6 space-y-4 shadow-xs">
              <h4 className="font-serif text-base font-medium text-[#1C2421]">
                Typical Section Structure
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {profData.section_structure.map((sec, idx) => (
                  <div key={idx} className="p-4 rounded-xl bg-[#FAF8F5] border border-[#E7E4DC] space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-serif font-bold text-sm text-[#16382C]">
                        {sec.section_name}
                      </span>
                      <span className="text-[11px] font-semibold text-[#616B66]">
                        {sec.total_marks} marks
                      </span>
                    </div>
                    <p className="text-xs text-[#616B66] italic">{sec.instructions}</p>
                    <div className="text-[11px] text-[#969E99] pt-1 border-t border-[#E7E4DC]">
                      {sec.question_count} questions · ~{sec.marks_per_question} marks each
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </>
  );
}
