import { ShieldCheck } from 'lucide-react';

export default function MultimodalHighlights({ createdExam }) {
  return (
    <>
      {createdExam?.multimodal_metadata && (
        <div className="p-3.5 rounded-2xl bg-[#FAF8F5] border border-[#E7E4DC] flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2 text-[#16382C] font-semibold">
            <ShieldCheck size={16} className="text-[#16382C]" />
            <span>Multimodal Elements Understood:</span>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-[11px] text-[#616B66]">
            <span>📊 {createdExam.multimodal_metadata.total_tables || 0} Tables</span>
            <span>✦ {createdExam.multimodal_metadata.total_diagrams || 0} Diagrams / Automata</span>
            <span>∑ {createdExam.multimodal_metadata.total_equations || 0} Equations</span>
            <span>💻 {createdExam.multimodal_metadata.total_code_blocks || 0} Code snippets</span>
          </div>
        </div>
      )}
    </>
  );
}
