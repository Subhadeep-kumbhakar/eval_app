import { Sparkles, Loader2 } from 'lucide-react';

export default function GenerationProgress({ generating, handleGenerate, setStep, taskMessage, taskProgress }) {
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

      <div className="pt-4 border-t border-[#F5F2EA] flex items-center justify-between">
        <button
          onClick={() => {
            if (!generating) setStep(0);
          }}
          disabled={generating}
          className="text-xs font-medium text-[#616B66] hover:text-[#1C2421] cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
        >
          ← Back to Material
        </button>
        <button
          onClick={() => handleGenerate()}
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
              <span>Generate Paper</span>
            </>
          )}
        </button>
      </div>
    </>
  );
}
