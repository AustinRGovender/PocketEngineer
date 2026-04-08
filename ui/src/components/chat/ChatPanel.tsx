import { useEffect, useRef } from 'react';
import { Wifi, WifiOff } from 'lucide-react';
import { useChat } from '@/api/useChat';
import { MessageBubble } from './MessageBubble';
import { ChatInput } from './ChatInput';

export function ChatPanel() {
  const { messages, sendMessage, isConnected, reconnect, isTyping } = useChat();
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isTyping]);

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Connection status bar */}
      <div className="flex items-center justify-between px-4 py-1.5 border-b border-border text-xs">
        <div className="flex items-center gap-2">
          {isConnected ? (
            <>
              <Wifi size={12} className="text-success" />
              <span className="text-success">Connected</span>
            </>
          ) : (
            <>
              <WifiOff size={12} className="text-error" />
              <span className="text-error">Disconnected</span>
              <button
                onClick={reconnect}
                className="ml-2 text-gold hover:text-gold-light underline"
              >
                Reconnect
              </button>
            </>
          )}
        </div>
        <span className="text-text-muted">{messages.length} messages</span>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center animate-fade-in">
            <div className="text-4xl mb-4 text-gold text-gold-glow font-mono">PE</div>
            <h2 className="text-lg font-semibold text-text mb-2">
              Welcome to PocketEngineer
            </h2>
            <p className="text-sm text-text-muted max-w-md">
              Describe your project and I will orchestrate a full development pipeline --
              from requirements to deployment -- using specialized AI agents.
            </p>
            <div className="mt-6 grid grid-cols-2 gap-3 max-w-lg w-full">
              {[
                'Build a REST API for a task management app',
                'Create a CLI tool for parsing CSV files',
                'Design a microservice for user authentication',
                'Set up a monitoring dashboard with alerts',
              ].map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => sendMessage(prompt)}
                  className="text-left text-xs text-text-muted border border-border rounded-lg p-3 hover:border-gold/40 hover:text-text hover:bg-surface-light transition-all"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {isTyping && (
          <div className="flex items-center gap-2 text-text-muted text-sm animate-fade-in">
            <div className="flex gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-gold animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-gold animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-gold animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
            <span>PocketEngineer is thinking...</span>
          </div>
        )}
      </div>

      {/* Input */}
      <ChatInput onSend={sendMessage} disabled={!isConnected} />
    </div>
  );
}
