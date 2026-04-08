import { CheckCircle2, Clock, XCircle } from 'lucide-react';
import type { QualityGateResult } from '@/types';

interface Props {
  phase: string;
  gate: QualityGateResult;
}

export function QualityGateIndicator({ phase, gate }: Props) {
  const passedCount = gate.checks.filter((c) => c.passed).length;
  const totalCount = gate.checks.length;

  return (
    <div
      className={`flex items-center gap-2 px-3 py-2 rounded-lg border text-sm ${
        gate.passed
          ? 'border-success/30 bg-success/5'
          : 'border-error/30 bg-error/5'
      }`}
      title={gate.checks.map((c) => `${c.passed ? '[PASS]' : '[FAIL]'} ${c.name}: ${c.message}`).join('\n')}
    >
      {gate.passed ? (
        <CheckCircle2 size={14} className="text-success flex-shrink-0" />
      ) : (
        <XCircle size={14} className="text-error flex-shrink-0" />
      )}
      <div>
        <div className={`font-medium text-xs ${gate.passed ? 'text-success' : 'text-error'}`}>
          {phase}
        </div>
        <div className="text-[10px] text-text-muted">
          {passedCount}/{totalCount} checks
        </div>
      </div>
    </div>
  );
}
