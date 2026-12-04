import { Check, AlertCircle } from 'lucide-react';
import { Badge, TypeBadge } from '../ui';
import MathText from '../MathText';

export default function QuestionReviewList({ generating, handlePublish, questions, setStep }) {
  return (
    <>
      <div className="space-y-4">
        {questions.map((q, idx) => (
          <div 
            key={q.id || idx} 
            className="p-5 rounded-2xl border border-[#E7E4DC] bg-[#FAF8F5] space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-serif font-bold text-[#16382C] text-sm">
                  Q{idx + 1}
                </span>
                <TypeBadge type={q.question_type} />
                <Badge tone="outline">{q.marks || 2} marks</Badge>

                {/* Phase 3 Validation Badges */}
                {q.validation_status === 'REGENERATED' ? (
                  <Badge tone="primary">✦ Regenerated (Attempt {q.regeneration_attempts || 1})</Badge>
                ) : q.validation_status === 'FLAGGED' ? (
                  <Badge tone="danger">⚠ Flagged for Review</Badge>
                ) : (
                  <Badge tone="emerald">✓ Valid ({Math.round((q.validation_score || 1.0) * 100)}%)</Badge>
                )}

                {q.detected_duplicates && q.detected_duplicates.length > 0 && (
                  <Badge tone="neutral">Duplicate resolved with Q{q.detected_duplicates.join(', ')}</Badge>
                )}
              </div>
              <span className="text-xs text-[#969E99]">
                Topic: {q.topic || 'General'}
              </span>
            </div>

            <p className="font-serif text-base text-[#1C2421]">
              <MathText text={q.question_text} />
            </p>

            {/* Validation Quality Notes (if issues identified) */}
            {q.validation_details?.issues && q.validation_details.issues.length > 0 && (
              <div className="p-3 rounded-xl bg-amber-50/80 border border-amber-200/80 text-[11px] text-amber-900 space-y-1">
                <div className="font-semibold flex items-center gap-1 text-amber-800">
                  <AlertCircle size={13} />
                  <span>Quality Review Notes:</span>
                </div>
                <ul className="list-disc list-inside space-y-0.5 text-amber-700">
                  {q.validation_details.issues.map((iss, iIdx) => (
                    <li key={iIdx}>{iss}</li>
                  ))}
                </ul>
              </div>
            )}

            {q.question_type === 'mcq' && q.options?.length > 0 && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                {q.options.map((opt, j) => {
                  const isCorrect = String(opt).trim().startsWith(String(q.correct_answer).trim().slice(0, 1));
                  return (
                    <div
                      key={j}
                      className={`p-2.5 rounded-xl text-xs border ${
                        isCorrect 
                          ? 'bg-[#E8EFE9] border-emerald-300 text-[#16382C] font-semibold' 
                          : 'bg-white border-[#E7E4DC] text-[#616B66]'
                      }`}
                    >
                      <MathText text={opt} /> {isCorrect && '✓'}
                    </div>
                  );
                })}
              </div>
            )}

            <div className="pt-2 border-t border-[#E7E4DC] text-xs text-[#616B66] flex items-start gap-2">
              <span className="font-semibold text-[#16382C]">Answer Key:</span>
              <span className="flex-1 text-[#1C2421]">
                <MathText text={q.correct_answer} />
              </span>
            </div>
          </div>
        ))}
      </div>

      <div className="pt-6 border-t border-[#F5F2EA] flex items-center justify-between">
        <button
          onClick={() => {
            if (!generating) setStep(1);
          }}
          disabled={generating}
          className="text-xs font-medium text-[#616B66] hover:text-[#1C2421] cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
        >
          ← Back to Blueprint
        </button>
        <button
          onClick={handlePublish}
          disabled={generating}
          className="bg-[#16382C] hover:bg-[#112E24] text-white px-7 py-3 rounded-xl font-medium text-xs sm:text-sm flex items-center gap-2 cursor-pointer shadow-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Check size={16} />
          <span>Publish & Finish</span>
        </button>
      </div>
    </>
  );
}
