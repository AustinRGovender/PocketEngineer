import { useState } from 'react';
import { Columns, Rows } from 'lucide-react';

interface DiffLine {
  type: 'added' | 'removed' | 'unchanged';
  content: string;
  oldLineNum?: number;
  newLineNum?: number;
}

interface Props {
  oldContent: string;
  newContent: string;
  oldLabel?: string;
  newLabel?: string;
  language?: string;
}

function computeDiff(oldText: string, newText: string): DiffLine[] {
  const oldLines = oldText.split('\n');
  const newLines = newText.split('\n');
  const result: DiffLine[] = [];

  // Simple line-by-line diff (LCS-based would be ideal, but this is functional)
  let oi = 0;
  let ni = 0;
  let oldNum = 1;
  let newNum = 1;

  while (oi < oldLines.length || ni < newLines.length) {
    if (oi >= oldLines.length) {
      result.push({ type: 'added', content: newLines[ni], newLineNum: newNum++ });
      ni++;
    } else if (ni >= newLines.length) {
      result.push({ type: 'removed', content: oldLines[oi], oldLineNum: oldNum++ });
      oi++;
    } else if (oldLines[oi] === newLines[ni]) {
      result.push({ type: 'unchanged', content: oldLines[oi], oldLineNum: oldNum++, newLineNum: newNum++ });
      oi++;
      ni++;
    } else {
      // Look ahead for match
      let foundOld = -1;
      let foundNew = -1;
      for (let look = 1; look < 5; look++) {
        if (oi + look < oldLines.length && oldLines[oi + look] === newLines[ni]) {
          foundOld = look;
          break;
        }
        if (ni + look < newLines.length && oldLines[oi] === newLines[ni + look]) {
          foundNew = look;
          break;
        }
      }

      if (foundOld > 0 && (foundNew < 0 || foundOld <= foundNew)) {
        for (let k = 0; k < foundOld; k++) {
          result.push({ type: 'removed', content: oldLines[oi++], oldLineNum: oldNum++ });
        }
      } else if (foundNew > 0) {
        for (let k = 0; k < foundNew; k++) {
          result.push({ type: 'added', content: newLines[ni++], newLineNum: newNum++ });
        }
      } else {
        result.push({ type: 'removed', content: oldLines[oi++], oldLineNum: oldNum++ });
        result.push({ type: 'added', content: newLines[ni++], newLineNum: newNum++ });
      }
    }
  }

  return result;
}

export function DiffViewer({
  oldContent,
  newContent,
  oldLabel = 'Before',
  newLabel = 'After',
}: Props) {
  const [mode, setMode] = useState<'unified' | 'split'>('unified');
  const diff = computeDiff(oldContent, newContent);

  const addedCount = diff.filter((l) => l.type === 'added').length;
  const removedCount = diff.filter((l) => l.type === 'removed').length;

  return (
    <div className="flex flex-col h-full border border-border rounded-lg overflow-hidden bg-background">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-border bg-surface">
        <div className="flex items-center gap-4 text-xs">
          <span className="text-text-muted">{oldLabel}</span>
          <span className="text-text-muted">&rarr;</span>
          <span className="text-text-muted">{newLabel}</span>
          <span className="text-success">+{addedCount}</span>
          <span className="text-error">-{removedCount}</span>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setMode('unified')}
            className={`p-1 rounded transition-colors ${
              mode === 'unified' ? 'bg-surface-light text-gold' : 'text-text-muted hover:text-text'
            }`}
            title="Unified view"
          >
            <Rows size={14} />
          </button>
          <button
            onClick={() => setMode('split')}
            className={`p-1 rounded transition-colors ${
              mode === 'split' ? 'bg-surface-light text-gold' : 'text-text-muted hover:text-text'
            }`}
            title="Split view"
          >
            <Columns size={14} />
          </button>
        </div>
      </div>

      {/* Diff content */}
      <div className="flex-1 overflow-auto font-mono text-xs">
        {mode === 'unified' ? (
          <table className="w-full border-collapse">
            <tbody>
              {diff.map((line, i) => (
                <tr
                  key={i}
                  className={
                    line.type === 'added'
                      ? 'bg-success/10'
                      : line.type === 'removed'
                      ? 'bg-error/10'
                      : ''
                  }
                >
                  <td className="w-10 text-right pr-2 text-text-muted/30 select-none border-r border-border/30 py-0.5">
                    {line.oldLineNum ?? ''}
                  </td>
                  <td className="w-10 text-right pr-2 text-text-muted/30 select-none border-r border-border/30 py-0.5">
                    {line.newLineNum ?? ''}
                  </td>
                  <td className="w-6 text-center select-none py-0.5">
                    {line.type === 'added' && (
                      <span className="text-success">+</span>
                    )}
                    {line.type === 'removed' && (
                      <span className="text-error">-</span>
                    )}
                  </td>
                  <td className="px-2 py-0.5 whitespace-pre">
                    <span
                      className={
                        line.type === 'added'
                          ? 'text-success'
                          : line.type === 'removed'
                          ? 'text-error'
                          : 'text-text'
                      }
                    >
                      {line.content}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="flex h-full">
            {/* Old side */}
            <div className="flex-1 border-r border-border overflow-auto">
              <div className="px-2 py-1 text-[10px] text-text-muted border-b border-border bg-surface sticky top-0">
                {oldLabel}
              </div>
              {diff
                .filter((l) => l.type !== 'added')
                .map((line, i) => (
                  <div
                    key={i}
                    className={`flex py-0.5 ${
                      line.type === 'removed' ? 'bg-error/10' : ''
                    }`}
                  >
                    <span className="w-10 text-right pr-2 text-text-muted/30 select-none flex-shrink-0">
                      {line.oldLineNum ?? ''}
                    </span>
                    <span
                      className={`px-2 whitespace-pre ${
                        line.type === 'removed' ? 'text-error' : 'text-text'
                      }`}
                    >
                      {line.content}
                    </span>
                  </div>
                ))}
            </div>
            {/* New side */}
            <div className="flex-1 overflow-auto">
              <div className="px-2 py-1 text-[10px] text-text-muted border-b border-border bg-surface sticky top-0">
                {newLabel}
              </div>
              {diff
                .filter((l) => l.type !== 'removed')
                .map((line, i) => (
                  <div
                    key={i}
                    className={`flex py-0.5 ${
                      line.type === 'added' ? 'bg-success/10' : ''
                    }`}
                  >
                    <span className="w-10 text-right pr-2 text-text-muted/30 select-none flex-shrink-0">
                      {line.newLineNum ?? ''}
                    </span>
                    <span
                      className={`px-2 whitespace-pre ${
                        line.type === 'added' ? 'text-success' : 'text-text'
                      }`}
                    >
                      {line.content}
                    </span>
                  </div>
                ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
