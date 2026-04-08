import { useState } from 'react';
import {
  Bot,
  ChevronDown,
  ChevronRight,
  AlertTriangle,
  ArrowRight,
  User,
  Wrench,
  Info,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import type { ChatMessage } from '@/types';

interface Props {
  message: ChatMessage;
}

export function MessageBubble({ message }: Props) {
  const [expanded, setExpanded] = useState(true);
  const time = new Date(message.timestamp).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  });

  // ── User message ──────────────────────────────────────────
  if (message.type === 'user_message') {
    return (
      <div className="flex justify-end animate-slide-up">
        <div className="max-w-[75%]">
          <div className="msg-user">
            <p className="text-sm whitespace-pre-wrap">{message.content}</p>
          </div>
          <div className="flex justify-end mt-1 gap-2 items-center">
            <span className="text-[10px] text-text-muted">{time}</span>
            <User size={12} className="text-text-muted" />
          </div>
        </div>
      </div>
    );
  }

  // ── Assistant message ─────────────────────────────────────
  if (message.type === 'assistant_message') {
    return (
      <div className="flex justify-start animate-slide-up">
        <div className="max-w-[85%]">
          <div className="flex items-center gap-2 mb-1">
            <Bot size={14} className="text-gold" />
            <span className="text-xs text-gold font-medium">PocketEngineer</span>
            <span className="text-[10px] text-text-muted">{time}</span>
          </div>
          <div className="msg-assistant markdown-content">
            <ReactMarkdown
              components={{
                code({ className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '');
                  const codeString = String(children).replace(/\n$/, '');

                  if (match) {
                    return (
                      <SyntaxHighlighter
                        style={oneDark}
                        language={match[1]}
                        PreTag="div"
                        className="syntax-highlighter"
                        customStyle={{
                          background: '#0a0a0f',
                          border: '1px solid #2a2a3e',
                          borderRadius: '0.5rem',
                        }}
                      >
                        {codeString}
                      </SyntaxHighlighter>
                    );
                  }

                  return (
                    <code className={className} {...props}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        </div>
      </div>
    );
  }

  // ── Agent delegation ──────────────────────────────────────
  if (message.type === 'agent_delegation') {
    const agentName = message.metadata?.agent_name ?? 'Agent';
    const phase = message.metadata?.phase ?? '';

    return (
      <div className="animate-slide-up">
        <div className="border border-gold/20 rounded-lg bg-gold/5 overflow-hidden">
          <button
            onClick={() => setExpanded(!expanded)}
            className="w-full flex items-center gap-3 px-4 py-2.5 text-left hover:bg-gold/10 transition-colors"
          >
            {expanded ? (
              <ChevronDown size={14} className="text-gold" />
            ) : (
              <ChevronRight size={14} className="text-gold" />
            )}
            <Bot size={14} className="text-gold" />
            <span className="text-sm font-medium text-gold">{agentName}</span>
            {phase && (
              <>
                <ArrowRight size={12} className="text-text-muted" />
                <span className="badge badge-gold">{phase}</span>
              </>
            )}
            <span className="text-[10px] text-text-muted ml-auto">{time}</span>
          </button>
          {expanded && (
            <div className="px-4 pb-3 text-sm text-text-muted border-t border-gold/10 pt-2">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>
      </div>
    );
  }

  // ── Phase change ──────────────────────────────────────────
  if (message.type === 'phase_change') {
    const status = message.metadata?.phase_status;
    const statusColors: Record<string, string> = {
      in_progress: 'bg-gold/20 text-gold border-gold/30',
      passed: 'bg-success/20 text-success border-success/30',
      failed: 'bg-error/20 text-error border-error/30',
      blocked: 'bg-warning/20 text-warning border-warning/30',
    };
    const cls = statusColors[status ?? ''] ?? 'bg-surface-light text-text-muted border-border';

    return (
      <div className="animate-fade-in">
        <div className={`text-center text-sm px-4 py-2 rounded-lg border ${cls}`}>
          <span className="font-medium">{message.content}</span>
          <span className="text-[10px] ml-3 opacity-70">{time}</span>
        </div>
      </div>
    );
  }

  // ── Tool use ──────────────────────────────────────────────
  if (message.type === 'tool_use') {
    return (
      <div className="animate-fade-in">
        <div className="flex items-center gap-2 text-xs text-text-muted px-2">
          <Wrench size={12} />
          <span className="font-mono">{message.metadata?.tool_name ?? 'tool'}</span>
          <span className="text-text-muted/50">--</span>
          <span className="truncate">{message.content}</span>
          <span className="text-[10px] ml-auto">{time}</span>
        </div>
      </div>
    );
  }

  // ── Error ─────────────────────────────────────────────────
  if (message.type === 'error') {
    return (
      <div className="animate-fade-in">
        <div className="flex items-start gap-2 px-4 py-3 bg-error/10 border border-error/30 rounded-lg">
          <AlertTriangle size={16} className="text-error flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm text-error">{message.content}</p>
            <span className="text-[10px] text-error/60">{time}</span>
          </div>
        </div>
      </div>
    );
  }

  // ── System / fallback ─────────────────────────────────────
  return (
    <div className="animate-fade-in">
      <div className="msg-system flex items-center gap-2 justify-center">
        <Info size={12} />
        <span>{message.content}</span>
        <span className="text-[10px] opacity-50">{time}</span>
      </div>
    </div>
  );
}
