import { useMemo } from 'react';
import { Copy, File, FileCode, FileJson, FileText } from 'lucide-react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import ReactMarkdown from 'react-markdown';
import { useArtifactContent } from '@/api/useArtifacts';

interface Props {
  filePath: string | null;
}

const LANG_MAP: Record<string, string> = {
  ts: 'typescript',
  tsx: 'tsx',
  js: 'javascript',
  jsx: 'jsx',
  py: 'python',
  rs: 'rust',
  go: 'go',
  java: 'java',
  rb: 'ruby',
  sh: 'bash',
  bash: 'bash',
  zsh: 'bash',
  yml: 'yaml',
  yaml: 'yaml',
  toml: 'toml',
  json: 'json',
  md: 'markdown',
  css: 'css',
  scss: 'scss',
  html: 'html',
  xml: 'xml',
  sql: 'sql',
  dockerfile: 'dockerfile',
  makefile: 'makefile',
  graphql: 'graphql',
  proto: 'protobuf',
};

function getLanguage(path: string): string {
  const ext = path.split('.').pop()?.toLowerCase() ?? '';
  const name = path.split('/').pop()?.toLowerCase() ?? '';

  if (name === 'dockerfile') return 'dockerfile';
  if (name === 'makefile') return 'makefile';

  return LANG_MAP[ext] ?? 'text';
}

function getFileIcon(path: string) {
  const lang = getLanguage(path);
  if (lang === 'json') return <FileJson size={14} className="text-warning" />;
  if (lang === 'markdown') return <FileText size={14} className="text-info" />;
  if (['typescript', 'tsx', 'javascript', 'jsx', 'python', 'rust', 'go'].includes(lang)) {
    return <FileCode size={14} className="text-gold" />;
  }
  return <File size={14} className="text-text-muted" />;
}

export function ArtifactViewer({ filePath }: Props) {
  const { data: content, isLoading, error } = useArtifactContent(filePath);
  const language = useMemo(() => (filePath ? getLanguage(filePath) : 'text'), [filePath]);

  const copyToClipboard = () => {
    if (content) {
      navigator.clipboard.writeText(content);
    }
  };

  if (!filePath) {
    return (
      <div className="flex items-center justify-center h-full text-sm text-text-muted/50">
        Select a file to view
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full text-sm text-text-muted">
        Loading...
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-full text-sm text-error">
        Failed to load file
      </div>
    );
  }

  const breadcrumbs = filePath.split('/');

  return (
    <div className="flex flex-col h-full">
      {/* Breadcrumb + actions */}
      <div className="flex items-center justify-between px-3 py-2 border-b border-border">
        <div className="flex items-center gap-1.5 text-xs text-text-muted overflow-hidden">
          {getFileIcon(filePath)}
          {breadcrumbs.map((part, i) => (
            <span key={i} className="flex items-center gap-1">
              {i > 0 && <span className="text-border">/</span>}
              <span className={i === breadcrumbs.length - 1 ? 'text-text font-medium' : ''}>
                {part}
              </span>
            </span>
          ))}
        </div>
        <button
          onClick={copyToClipboard}
          className="p-1 hover:bg-surface-light rounded transition-colors text-text-muted hover:text-text"
          title="Copy content"
        >
          <Copy size={13} />
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto">
        {language === 'markdown' ? (
          <div className="markdown-content p-4 text-sm">
            <ReactMarkdown>{content ?? ''}</ReactMarkdown>
          </div>
        ) : language === 'json' ? (
          <SyntaxHighlighter
            language="json"
            style={oneDark}
            customStyle={{
              background: '#0a0a0f',
              margin: 0,
              padding: '1rem',
              fontSize: '0.8rem',
              height: '100%',
            }}
            showLineNumbers
            lineNumberStyle={{ color: '#2a2a3e', minWidth: '2.5em' }}
          >
            {(() => {
              try {
                return JSON.stringify(JSON.parse(content ?? ''), null, 2);
              } catch {
                return content ?? '';
              }
            })()}
          </SyntaxHighlighter>
        ) : (
          <SyntaxHighlighter
            language={language}
            style={oneDark}
            customStyle={{
              background: '#0a0a0f',
              margin: 0,
              padding: '1rem',
              fontSize: '0.8rem',
              height: '100%',
            }}
            showLineNumbers
            lineNumberStyle={{ color: '#2a2a3e', minWidth: '2.5em' }}
          >
            {content ?? ''}
          </SyntaxHighlighter>
        )}
      </div>
    </div>
  );
}
