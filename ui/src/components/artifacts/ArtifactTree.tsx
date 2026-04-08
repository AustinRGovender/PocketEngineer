import { useState } from 'react';
import {
  ChevronDown,
  ChevronRight,
  File,
  FileCode,
  FileJson,
  FileText,
  Folder,
  FolderOpen,
  RefreshCw,
  Settings,
} from 'lucide-react';
import { useArtifactTree } from '@/api/useArtifacts';
import type { ArtifactNode } from '@/types';

interface Props {
  onSelectFile: (path: string) => void;
  selectedFile: string | null;
}

function getFileIcon(name: string, size = 14) {
  const ext = name.split('.').pop()?.toLowerCase() ?? '';
  if (['ts', 'tsx', 'js', 'jsx', 'py', 'rs', 'go', 'java', 'rb'].includes(ext)) {
    return <FileCode size={size} className="text-gold/70" />;
  }
  if (ext === 'json') return <FileJson size={size} className="text-warning/70" />;
  if (['md', 'txt', 'rst'].includes(ext)) return <FileText size={size} className="text-info/70" />;
  if (['yml', 'yaml', 'toml', 'ini', 'cfg'].includes(ext)) {
    return <Settings size={size} className="text-text-muted/70" />;
  }
  return <File size={size} className="text-text-muted/50" />;
}

interface TreeNodeProps {
  node: ArtifactNode;
  depth: number;
  selectedFile: string | null;
  onSelectFile: (path: string) => void;
}

function TreeNode({ node, depth, selectedFile, onSelectFile }: TreeNodeProps) {
  const [expanded, setExpanded] = useState(depth < 2);
  const isSelected = node.path === selectedFile;
  const isDir = node.type === 'directory';

  return (
    <div>
      <button
        onClick={() => {
          if (isDir) {
            setExpanded(!expanded);
          } else {
            onSelectFile(node.path);
          }
        }}
        className={`w-full flex items-center gap-1.5 py-1 pr-2 text-xs hover:bg-surface-light transition-colors ${
          isSelected
            ? 'bg-gold/10 text-gold'
            : 'text-text-muted hover:text-text'
        }`}
        style={{ paddingLeft: `${depth * 16 + 8}px` }}
      >
        {isDir ? (
          <>
            {expanded ? (
              <ChevronDown size={12} className="flex-shrink-0 text-text-muted/50" />
            ) : (
              <ChevronRight size={12} className="flex-shrink-0 text-text-muted/50" />
            )}
            {expanded ? (
              <FolderOpen size={14} className="flex-shrink-0 text-gold/60" />
            ) : (
              <Folder size={14} className="flex-shrink-0 text-gold/40" />
            )}
          </>
        ) : (
          <>
            <span className="w-3 flex-shrink-0" />
            {getFileIcon(node.name)}
          </>
        )}
        <span className="truncate">{node.name}</span>
      </button>

      {isDir && expanded && node.children && (
        <div className="animate-fade-in">
          {node.children
            .sort((a, b) => {
              if (a.type !== b.type) return a.type === 'directory' ? -1 : 1;
              return a.name.localeCompare(b.name);
            })
            .map((child) => (
              <TreeNode
                key={child.path}
                node={child}
                depth={depth + 1}
                selectedFile={selectedFile}
                onSelectFile={onSelectFile}
              />
            ))}
        </div>
      )}
    </div>
  );
}

export function ArtifactTree({ onSelectFile, selectedFile }: Props) {
  const { data: tree, isLoading, error, refetch } = useArtifactTree();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full text-xs text-text-muted p-4">
        Loading artifacts...
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-xs text-text-muted p-4 gap-2">
        <span>Failed to load</span>
        <button onClick={() => refetch()} className="text-gold hover:text-gold-light text-xs flex items-center gap-1">
          <RefreshCw size={11} />
          Retry
        </button>
      </div>
    );
  }

  if (!tree || tree.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-xs text-text-muted/50 p-4">
        No artifacts yet
      </div>
    );
  }

  return (
    <div className="py-1">
      <div className="flex items-center justify-between px-3 py-1.5">
        <span className="text-[10px] text-text-muted uppercase tracking-wider font-semibold">
          workspace/
        </span>
        <button
          onClick={() => refetch()}
          className="p-0.5 hover:bg-surface-light rounded text-text-muted hover:text-text transition-colors"
        >
          <RefreshCw size={11} />
        </button>
      </div>
      {tree
        .sort((a, b) => {
          if (a.type !== b.type) return a.type === 'directory' ? -1 : 1;
          return a.name.localeCompare(b.name);
        })
        .map((node) => (
          <TreeNode
            key={node.path}
            node={node}
            depth={0}
            selectedFile={selectedFile}
            onSelectFile={onSelectFile}
          />
        ))}
    </div>
  );
}
