import { Check, RefreshCw, Loader2 } from 'lucide-react';
import { Badge } from '../ui';

export default function RegenerationProgress({ config, createdExam, generating, handleGenerate, handlePublish, questions, taskMessage, taskProgress }) {
  return (
    <>
      {generating && (
        <div className="p-5 rounded-2xl bg-[#FAF8F5] border border-[#E7E4DC] space-y-3">
          <div className="flex items-center justify-between text-xs">
            <div className="flex items-center gap-2 text-[#16382C] font-semibold">
              <Loader2 size={14} className="animate-spin text-[#E05D38]" />
              <span>Generating Paper…</span>
            </div>
            <span className="font-mono text-xs text-[#616B66] font-medium">{taskProgress}%</span>
          </div>
          <div className="w-full bg-[#E7E4DC] h-2 rounded-full overflow-hidden">
            <div 
              className="bg-[#E05D38] h-full rounded-full transition-all duration-500 ease-out" 
              style={{ width: `${Math.max(5, taskProgress)}%` }}
            />
          </div>
          <div className="flex items-center justify-between text-[11px] text-[#616B66]">
            <span>{taskMessage || 'Synthesizing examination questions with AI…'}</span>
            <span className="text-[#969E99] italic">Celery task active</span>
          </div>
        </div>
      )}

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#F5F2EA] pb-6">
        <div>
          <div className="flex items-center gap-2">
            <Badge tone="sage">{questions.length} Items Synthesized</Badge>
            {createdExam?.multimodal_metadata?.has_multimodal_content && (
              <Badge tone="emerald">Multimodal Analysis Verified</Badge>
            )}
          </div>
          <h2 className="font-serif text-2xl font-normal text-[#1C2421] mt-2">
            {createdExam?.title || config.title}
          </h2>
          <p className="text-xs text-[#616B66] mt-0.5">
            Review synthesized questions and verified model answer keys before publishing.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="px-4 py-2.5 rounded-xl border border-[#E7E4DC] text-xs font-semibold text-[#16382C] hover:bg-[#FAF8F5] flex items-center gap-1.5 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {generating ? (
              <>
                <Loader2 size={13} className="animate-spin" />
                <span>Generating Paper…</span>
              </>
            ) : (
              <>
                <RefreshCw size={13} />
                <span>Regenerate Paper</span>
              </>
            )}
          </button>
          <button
            onClick={handlePublish}
            disabled={generating}
            className="bg-[#16382C] hover:bg-[#112E24] text-white px-5 py-2.5 rounded-xl font-medium text-xs sm:text-sm flex items-center gap-2 cursor-pointer shadow-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Check size={15} />
            <span>Publish Exam</span>
          </button>
        </div>
      </div>
    </>
  );
}
