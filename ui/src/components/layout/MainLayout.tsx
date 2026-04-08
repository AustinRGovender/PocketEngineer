import { useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { PanelRightClose, PanelRightOpen } from 'lucide-react';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { ChatPanel } from '../chat/ChatPanel';
import { ArtifactViewer } from '../artifacts/ArtifactViewer';
import { ArtifactTree } from '../artifacts/ArtifactTree';
import { PhaseTimeline } from '../pipeline/PhaseTimeline';

export function MainLayout() {
  const [rightPanelOpen, setRightPanelOpen] = useState(true);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const location = useLocation();

  const isSubRoute = location.pathname !== '/';

  return (
    <div className="h-screen flex flex-col bg-background overflow-hidden">
      <Header />

      <div className="flex-1 flex overflow-hidden">
        {/* Left sidebar */}
        <aside className="w-[250px] flex-shrink-0 border-r border-border bg-surface overflow-y-auto">
          <Sidebar />
        </aside>

        {/* Main content */}
        <main className="flex-1 flex flex-col overflow-hidden">
          {isSubRoute ? (
            <div className="flex-1 overflow-y-auto p-6">
              <Outlet />
            </div>
          ) : (
            <ChatPanel />
          )}

          {/* Bottom timeline */}
          <div className="border-t border-border">
            <PhaseTimeline />
          </div>
        </main>

        {/* Right panel - collapsible */}
        {rightPanelOpen && (
          <aside className="w-[350px] flex-shrink-0 border-l border-border bg-surface flex flex-col overflow-hidden">
            <div className="panel-header">
              <span className="text-sm font-medium text-text-muted uppercase tracking-wider">
                Artifacts
              </span>
              <button
                onClick={() => setRightPanelOpen(false)}
                className="p-1 hover:bg-surface-light rounded transition-colors text-text-muted hover:text-text"
              >
                <PanelRightClose size={16} />
              </button>
            </div>
            <div className="flex-1 flex flex-col overflow-hidden">
              <div className="h-[40%] border-b border-border overflow-y-auto">
                <ArtifactTree onSelectFile={setSelectedFile} selectedFile={selectedFile} />
              </div>
              <div className="flex-1 overflow-hidden">
                <ArtifactViewer filePath={selectedFile} />
              </div>
            </div>
          </aside>
        )}

        {/* Toggle button when panel is closed */}
        {!rightPanelOpen && (
          <button
            onClick={() => setRightPanelOpen(true)}
            className="absolute right-2 top-16 p-2 bg-surface border border-border rounded-lg hover:border-gold/40 transition-colors text-text-muted hover:text-gold z-10"
          >
            <PanelRightOpen size={16} />
          </button>
        )}
      </div>
    </div>
  );
}
