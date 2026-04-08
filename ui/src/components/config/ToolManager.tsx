import { useEffect, useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { Plus, Save, Settings, Trash2, X } from 'lucide-react';
import { apiClient } from '@/api/client';
import { useConfigStore } from '@/stores/configStore';
import type { ToolConfig } from '@/types';

const EMPTY_TOOL: ToolConfig = {
  name: '',
  command: '',
  description: '',
  used_by: [],
  enabled: true,
};

export function ToolManager() {
  const { tools, setTools, addTool, removeTool, updateTool } = useConfigStore();
  const [showAddForm, setShowAddForm] = useState(false);
  const [newTool, setNewTool] = useState<ToolConfig>({ ...EMPTY_TOOL });
  const [editingIdx, setEditingIdx] = useState<number | null>(null);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  const { isLoading } = useQuery({
    queryKey: ['config'],
    queryFn: async () => {
      const config = await apiClient.getConfig();
      setTools(config.tools);
      return config;
    },
  });

  const saveMutation = useMutation({
    mutationFn: (updatedTools: ToolConfig[]) => apiClient.updateTools(updatedTools),
    onSuccess: (data) => {
      setTools(data);
      setSaveMessage('Tools saved successfully');
      setTimeout(() => setSaveMessage(null), 3000);
    },
    onError: () => {
      setSaveMessage('Failed to save tools');
      setTimeout(() => setSaveMessage(null), 3000);
    },
  });

  const handleAddTool = () => {
    if (!newTool.name.trim() || !newTool.command.trim()) return;
    addTool({ ...newTool });
    setNewTool({ ...EMPTY_TOOL });
    setShowAddForm(false);
  };

  const handleSave = () => {
    saveMutation.mutate(tools);
  };

  if (isLoading) {
    return <div className="text-sm text-text-muted p-8 text-center">Loading tools...</div>;
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text flex items-center gap-2">
          <Settings size={20} className="text-gold" />
          Tool Registry
        </h1>
        <div className="flex items-center gap-3">
          {saveMessage && (
            <span className={`text-xs ${saveMessage.includes('Failed') ? 'text-error' : 'text-success'}`}>
              {saveMessage}
            </span>
          )}
          <button
            onClick={handleSave}
            disabled={saveMutation.isPending}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gold text-background text-xs font-medium hover:bg-gold-light transition-colors disabled:opacity-50"
          >
            <Save size={12} />
            Save Changes
          </button>
        </div>
      </div>

      {/* Tool list */}
      <div className="space-y-3">
        {tools.map((tool, idx) => (
          <div
            key={`${tool.name}-${idx}`}
            className="border border-border rounded-lg bg-surface p-4"
          >
            {editingIdx === idx ? (
              /* Inline edit mode */
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
                      Name
                    </label>
                    <input
                      value={tool.name}
                      onChange={(e) => updateTool(idx, { ...tool, name: e.target.value })}
                      className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text focus:outline-none focus:border-gold/50"
                    />
                  </div>
                  <div>
                    <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
                      Command
                    </label>
                    <input
                      value={tool.command}
                      onChange={(e) => updateTool(idx, { ...tool, command: e.target.value })}
                      className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text font-mono focus:outline-none focus:border-gold/50"
                    />
                  </div>
                </div>
                <div>
                  <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
                    Description
                  </label>
                  <input
                    value={tool.description}
                    onChange={(e) => updateTool(idx, { ...tool, description: e.target.value })}
                    className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text focus:outline-none focus:border-gold/50"
                  />
                </div>
                <div>
                  <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
                    Used By (comma-separated agent IDs)
                  </label>
                  <input
                    value={tool.used_by.join(', ')}
                    onChange={(e) =>
                      updateTool(idx, {
                        ...tool,
                        used_by: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                      })
                    }
                    className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text font-mono focus:outline-none focus:border-gold/50"
                  />
                </div>
                <div className="flex justify-end">
                  <button
                    onClick={() => setEditingIdx(null)}
                    className="text-xs text-gold hover:text-gold-light"
                  >
                    Done Editing
                  </button>
                </div>
              </div>
            ) : (
              /* View mode */
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-sm">{tool.name}</span>
                    <span
                      className={`badge ${tool.enabled ? 'badge-success' : 'bg-surface-light text-text-muted'}`}
                    >
                      {tool.enabled ? 'Enabled' : 'Disabled'}
                    </span>
                  </div>
                  <div className="text-xs text-text-muted mt-1">{tool.description}</div>
                  <div className="text-xs font-mono text-text-muted/50 mt-1">
                    $ {tool.command}
                  </div>
                  {tool.used_by.length > 0 && (
                    <div className="flex items-center gap-1.5 mt-2 flex-wrap">
                      {tool.used_by.map((agentId) => (
                        <span key={agentId} className="badge bg-surface-light text-text-muted text-[10px]">
                          {agentId}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-1 ml-4 flex-shrink-0">
                  <button
                    onClick={() => setEditingIdx(idx)}
                    className="p-1.5 rounded hover:bg-surface-light text-text-muted hover:text-gold transition-colors"
                    title="Edit"
                  >
                    <Settings size={13} />
                  </button>
                  <button
                    onClick={() => {
                      if (confirm(`Remove tool "${tool.name}"?`)) {
                        removeTool(idx);
                      }
                    }}
                    className="p-1.5 rounded hover:bg-error/10 text-text-muted hover:text-error transition-colors"
                    title="Remove"
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}

        {tools.length === 0 && (
          <div className="text-center py-8 text-text-muted text-sm">
            No tools registered. Add one below.
          </div>
        )}
      </div>

      {/* Add tool form */}
      {showAddForm ? (
        <div className="border border-gold/30 rounded-lg bg-gold/5 p-4 space-y-3 animate-fade-in">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gold">Add New Tool</span>
            <button onClick={() => setShowAddForm(false)} className="text-text-muted hover:text-text">
              <X size={14} />
            </button>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
                Name *
              </label>
              <input
                value={newTool.name}
                onChange={(e) => setNewTool({ ...newTool, name: e.target.value })}
                placeholder="e.g., eslint"
                className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text focus:outline-none focus:border-gold/50"
              />
            </div>
            <div>
              <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
                Command *
              </label>
              <input
                value={newTool.command}
                onChange={(e) => setNewTool({ ...newTool, command: e.target.value })}
                placeholder="e.g., npx eslint ."
                className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text font-mono focus:outline-none focus:border-gold/50"
              />
            </div>
          </div>
          <div>
            <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
              Description
            </label>
            <input
              value={newTool.description}
              onChange={(e) => setNewTool({ ...newTool, description: e.target.value })}
              placeholder="What does this tool do?"
              className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text focus:outline-none focus:border-gold/50"
            />
          </div>
          <div>
            <label className="text-[10px] text-text-muted uppercase tracking-wider block mb-1">
              Used By (comma-separated)
            </label>
            <input
              value={newTool.used_by.join(', ')}
              onChange={(e) =>
                setNewTool({
                  ...newTool,
                  used_by: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                })
              }
              placeholder="e.g., implementation, code_review"
              className="w-full bg-background border border-border rounded px-3 py-1.5 text-sm text-text font-mono focus:outline-none focus:border-gold/50"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              onClick={() => setShowAddForm(false)}
              className="px-3 py-1.5 text-xs text-text-muted hover:text-text"
            >
              Cancel
            </button>
            <button
              onClick={handleAddTool}
              disabled={!newTool.name.trim() || !newTool.command.trim()}
              className="px-4 py-1.5 text-xs bg-gold text-background rounded-lg font-medium hover:bg-gold-light disabled:opacity-40 transition-colors"
            >
              Add Tool
            </button>
          </div>
        </div>
      ) : (
        <button
          onClick={() => setShowAddForm(true)}
          className="w-full flex items-center justify-center gap-2 py-3 border border-dashed border-border rounded-lg text-sm text-text-muted hover:text-gold hover:border-gold/40 transition-colors"
        >
          <Plus size={14} />
          Add Tool
        </button>
      )}
    </div>
  );
}
