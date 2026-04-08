import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { CheckCircle2, ChevronDown, ChevronRight, Save, Shield, X } from 'lucide-react';
import { apiClient } from '@/api/client';
import { useConfigStore } from '@/stores/configStore';
import type { QualityGateConfig } from '@/types';

export function QualityGateEditor() {
  const { qualityGates, setQualityGates, updateQualityGate } = useConfigStore();
  const [expandedIdx, setExpandedIdx] = useState<number | null>(null);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  const { isLoading } = useQuery({
    queryKey: ['config'],
    queryFn: async () => {
      const config = await apiClient.getConfig();
      setQualityGates(config.quality_gates);
      return config;
    },
  });

  const saveMutation = useMutation({
    mutationFn: (gates: QualityGateConfig[]) => apiClient.updateQualityGates(gates),
    onSuccess: (data) => {
      setQualityGates(data);
      setSaveMessage('Quality gates saved');
      setTimeout(() => setSaveMessage(null), 3000);
    },
    onError: () => {
      setSaveMessage('Failed to save');
      setTimeout(() => setSaveMessage(null), 3000);
    },
  });

  if (isLoading) {
    return <div className="text-sm text-text-muted p-8 text-center">Loading quality gates...</div>;
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text flex items-center gap-2">
          <Shield size={20} className="text-gold" />
          Quality Gates
        </h1>
        <div className="flex items-center gap-3">
          {saveMessage && (
            <span className={`text-xs ${saveMessage.includes('Failed') ? 'text-error' : 'text-success'}`}>
              {saveMessage}
            </span>
          )}
          <button
            onClick={() => saveMutation.mutate(qualityGates)}
            disabled={saveMutation.isPending}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gold text-background text-xs font-medium hover:bg-gold-light transition-colors disabled:opacity-50"
          >
            <Save size={12} />
            Save Changes
          </button>
        </div>
      </div>

      <p className="text-sm text-text-muted">
        Configure quality gates for each pipeline phase. A phase must pass its quality gate before the next phase can begin.
      </p>

      {/* Gates list */}
      <div className="space-y-3">
        {qualityGates.map((gate, idx) => {
          const isExpanded = expandedIdx === idx;

          return (
            <div key={gate.phase} className="border border-border rounded-lg bg-surface overflow-hidden">
              {/* Header */}
              <button
                onClick={() => setExpandedIdx(isExpanded ? null : idx)}
                className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-surface-light transition-colors"
              >
                {isExpanded ? (
                  <ChevronDown size={14} className="text-text-muted" />
                ) : (
                  <ChevronRight size={14} className="text-text-muted" />
                )}
                <CheckCircle2 size={14} className="text-gold" />
                <span className="font-medium text-sm flex-1">{gate.phase}</span>
                <span className="badge badge-info text-[10px]">
                  {gate.required_artifacts.length} artifacts
                </span>
                <span className="badge badge-gold text-[10px]">
                  {gate.pass_criteria.length} criteria
                </span>
                <span
                  className={`badge text-[10px] ${
                    gate.auto_approve ? 'badge-success' : 'badge-warning'
                  }`}
                >
                  {gate.auto_approve ? 'Auto' : 'Manual'}
                </span>
              </button>

              {/* Expanded editor */}
              {isExpanded && (
                <div className="px-4 pb-4 space-y-4 border-t border-border pt-4 animate-fade-in">
                  {/* Required artifacts */}
                  <div>
                    <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-2">
                      Required Artifacts (one per line)
                    </label>
                    <textarea
                      value={gate.required_artifacts.join('\n')}
                      onChange={(e) =>
                        updateQualityGate(idx, {
                          ...gate,
                          required_artifacts: e.target.value.split('\n').filter(Boolean),
                        })
                      }
                      rows={4}
                      className="w-full bg-background border border-border rounded px-3 py-2 text-sm text-text font-mono focus:outline-none focus:border-gold/50 resize-none"
                      placeholder="requirements.md&#10;architecture.md&#10;..."
                    />
                  </div>

                  {/* Pass criteria */}
                  <div>
                    <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-2">
                      Pass Criteria (one per line)
                    </label>
                    <textarea
                      value={gate.pass_criteria.join('\n')}
                      onChange={(e) =>
                        updateQualityGate(idx, {
                          ...gate,
                          pass_criteria: e.target.value.split('\n').filter(Boolean),
                        })
                      }
                      rows={4}
                      className="w-full bg-background border border-border rounded px-3 py-2 text-sm text-text focus:outline-none focus:border-gold/50 resize-none"
                      placeholder="All required artifacts present&#10;Code coverage > 80%&#10;..."
                    />
                  </div>

                  {/* Auto-approve toggle */}
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="text-sm text-text">Auto-approve</span>
                      <p className="text-xs text-text-muted mt-0.5">
                        Automatically approve this gate when all criteria are met.
                      </p>
                    </div>
                    <button
                      onClick={() =>
                        updateQualityGate(idx, {
                          ...gate,
                          auto_approve: !gate.auto_approve,
                        })
                      }
                      className={`w-10 h-5 rounded-full transition-colors relative ${
                        gate.auto_approve ? 'bg-gold' : 'bg-border'
                      }`}
                    >
                      <span
                        className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${
                          gate.auto_approve ? 'left-[22px]' : 'left-0.5'
                        }`}
                      />
                    </button>
                  </div>
                </div>
              )}
            </div>
          );
        })}

        {qualityGates.length === 0 && (
          <div className="text-center py-8 text-text-muted text-sm">
            No quality gates configured.
          </div>
        )}
      </div>
    </div>
  );
}
