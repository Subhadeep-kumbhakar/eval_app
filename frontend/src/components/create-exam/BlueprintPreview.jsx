import { Sparkles, Loader2, AlertCircle } from 'lucide-react';
import { Badge } from '../ui';

export default function BlueprintPreview({ clarificationAnswers, clarifications, config, generating, handleApplyClarification, handleGenerate, parsedBlueprint, setClarificationAnswers, setShowBlueprintPreview, showBlueprintPreview }) {
  return (
    <>
      {showBlueprintPreview && parsedBlueprint && (
        <div className="border-2 border-[#16382C]/20 bg-[#FAF8F5] rounded-3xl p-6 sm:p-8 space-y-6 animate-fadeIn">
          {/* Preview Header */}
          <div className="border-b border-[#E7E4DC] pb-4 flex items-center justify-between flex-wrap gap-2">
            <div>
              <span className="text-xs uppercase tracking-widest text-[#16382C] font-semibold">
                AI Understood Your Requirements
              </span>
              <h3 className="font-serif text-2xl text-[#1C2421] mt-0.5">
                Structured Exam Blueprint Preview
              </h3>
              <p className="text-xs text-[#616B66] mt-0.5">
                Subject: <strong className="text-[#1C2421]">{parsedBlueprint.subject || config.subject}</strong>
                {parsedBlueprint.total_marks && <span> · Total Marks: <strong>{parsedBlueprint.total_marks}</strong></span>}
                {parsedBlueprint.duration_minutes && <span> · Duration: <strong>{parsedBlueprint.duration_minutes}m</strong></span>}
              </p>
            </div>
            <Badge tone="emerald">Blueprint Ready</Badge>
          </div>

          {/* Clarification Box if AI needs details */}
          {clarifications.length > 0 && (
            <div className="p-5 rounded-2xl bg-amber-50/90 border border-amber-200 text-amber-900 space-y-3">
              <div className="flex items-center gap-2">
                <AlertCircle size={17} className="text-amber-600" />
                <h4 className="font-semibold text-xs tracking-wider uppercase text-amber-800">
                  AI Needs Clarification
                </h4>
              </div>
              <div className="space-y-3 pt-1">
                {clarifications.map((qText, idx) => (
                  <div key={idx} className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3 bg-white rounded-xl border border-amber-200">
                    <span className="text-xs font-medium text-amber-950">{qText}</span>
                    <div className="flex items-center gap-2">
                      <input
                        type="number"
                        min="1"
                        max="20"
                        value={clarificationAnswers[idx] ?? 2}
                        onChange={(e) => setClarificationAnswers({ ...clarificationAnswers, [idx]: Number(e.target.value) })}
                        className="w-20 px-2.5 py-1.5 text-xs rounded-lg border border-amber-300 outline-none text-center font-bold bg-white"
                      />
                      <span className="text-[11px] text-amber-700">questions</span>
                    </div>
                  </div>
                ))}
                <div className="flex justify-end pt-1">
                  <button
                    type="button"
                    onClick={handleApplyClarification}
                    className="bg-amber-600 hover:bg-amber-700 text-white px-5 py-2 rounded-xl text-xs font-semibold cursor-pointer shadow-sm transition-colors"
                  >
                    Continue
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Parsed Blueprint Question Items */}
          {(() => {
            const qItems = parsedBlueprint.questions || parsedBlueprint.question_requirements || [];
            return (
              <div className="space-y-3">
                <h4 className="text-xs uppercase tracking-wider text-[#969E99] font-medium font-sans">
                  Question Specifications ({qItems.length})
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {qItems.map((q, idx) => (
                    <div key={idx} className="p-4 bg-white rounded-2xl border border-[#E7E4DC] shadow-xs space-y-2">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <span className="text-emerald-700 font-bold text-sm">✓</span>
                          <span className="font-serif font-bold text-sm text-[#1C2421]">
                            {q.count ? `${q.count} ${q.topic} question${q.count > 1 ? 's' : ''}` : (q.topic || 'Question')}
                          </span>
                        </div>
                        {q.marks && (
                          <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-[#FAF8F5] border border-[#E7E4DC] text-[#16382C] font-semibold">
                            {q.marks} marks
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-[#616B66] space-y-1 pl-5">
                        {(q.question_type || q.archetype) && (
                          <div className="flex items-center gap-1.5">
                            <span className="text-[#969E99]">•</span>
                            <span>Type: <strong className="capitalize text-[#16382C]">{q.archetype || q.question_type}-based</strong></span>
                          </div>
                        )}
                        <div className="flex items-center gap-1.5">
                          <span className="text-[#969E99]">•</span>
                          <span>Difficulty: <strong className="capitalize text-[#1C2421]">{q.difficulty || 'Medium'}</strong></span>
                        </div>
                        {q.unit && (
                          <div className="flex items-center gap-1.5">
                            <span className="text-[#969E99]">•</span>
                            <span>Unit: <strong>{q.unit}</strong></span>
                          </div>
                        )}
                        {q.guidance && (
                          <div className="flex items-center gap-1.5">
                            <span className="text-[#969E99]">•</span>
                            <span className="italic text-[#616B66]">{q.guidance}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })()}

          {/* Global Requirements Flags */}
          <div className="space-y-2 pt-2 border-t border-[#E7E4DC]">
            <h4 className="text-xs uppercase tracking-wider text-[#969E99] font-medium font-sans">
              Global Style & Constraints
            </h4>
            <div className="flex flex-wrap gap-2 text-xs">
              {parsedBlueprint.global_requirements?.university_style && (
                <div className="px-3 py-1.5 bg-[#E8EFE9] text-[#16382C] rounded-xl font-medium flex items-center gap-1.5">
                  <span>✓</span>
                  <span>University-style paper</span>
                </div>
              )}
              {parsedBlueprint.global_requirements?.avoid_direct_definitions && (
                <div className="px-3 py-1.5 bg-[#E8EFE9] text-[#16382C] rounded-xl font-medium flex items-center gap-1.5">
                  <span>✓</span>
                  <span>Avoid direct definition questions</span>
                </div>
              )}
              {parsedBlueprint.global_requirements?.application_based && (
                <div className="px-3 py-1.5 bg-[#E8EFE9] text-[#16382C] rounded-xl font-medium flex items-center gap-1.5">
                  <span>✓</span>
                  <span>Application & scenario-based</span>
                </div>
              )}
              {parsedBlueprint.global_requirements?.problem_solving && (
                <div className="px-3 py-1.5 bg-[#E8EFE9] text-[#16382C] rounded-xl font-medium flex items-center gap-1.5">
                  <span>✓</span>
                  <span>Problem-solving focus</span>
                </div>
              )}
              {parsedBlueprint.global_requirements?.numerical_heavy && (
                <div className="px-3 py-1.5 bg-[#E8EFE9] text-[#16382C] rounded-xl font-medium flex items-center gap-1.5">
                  <span>✓</span>
                  <span>Numerical-heavy formulation</span>
                </div>
              )}
              {parsedBlueprint.global_requirements?.theory_heavy && (
                <div className="px-3 py-1.5 bg-[#E8EFE9] text-[#16382C] rounded-xl font-medium flex items-center gap-1.5">
                  <span>✓</span>
                  <span>Theory & rigorous proofs</span>
                </div>
              )}
              {parsedBlueprint.global_requirements?.unit_notes && Object.entries(parsedBlueprint.global_requirements.unit_notes).map(([u, n]) => (
                <div key={u} className="px-3 py-1.5 bg-[#E8EFE9] text-[#16382C] rounded-xl font-medium flex items-center gap-1.5">
                  <span>✓</span>
                  <span>Unit {u}: {n}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Blueprint Action Buttons */}
          <div className="pt-4 border-t border-[#E7E4DC] flex items-center justify-between flex-wrap gap-3">
            <button
              type="button"
              onClick={() => setShowBlueprintPreview(false)}
              className="px-5 py-2.5 rounded-xl border border-[#E7E4DC] text-xs font-semibold text-[#616B66] hover:text-[#1C2421] hover:bg-white cursor-pointer transition-colors"
            >
              Edit Requirements
            </button>
            <button
              type="button"
              onClick={() => handleGenerate(parsedBlueprint)}
              disabled={generating}
              className="bg-[#E05D38] hover:bg-[#C94B27] text-white px-7 py-3 rounded-xl font-medium text-xs sm:text-sm flex items-center gap-2 cursor-pointer transition-colors shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {generating ? (
                <>
                  <Loader2 size={16} className="animate-spin" />
                  <span>Generating Paper…</span>
                </>
              ) : (
                <>
                  <Sparkles size={16} />
                  <span>Confirm & Generate</span>
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </>
  );
}
