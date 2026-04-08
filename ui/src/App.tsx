import { Routes, Route } from 'react-router-dom';
import { MainLayout } from './components/layout/MainLayout';
import { PipelineDashboard } from './components/pipeline/PipelineDashboard';
import { AgentGrid } from './components/agents/AgentGrid';
import { ToolManager } from './components/config/ToolManager';
import { QualityGateEditor } from './components/config/QualityGateEditor';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<MainLayout />}>
        <Route index element={null} />
        <Route path="pipeline" element={<PipelineDashboard />} />
        <Route path="agents" element={<AgentGrid />} />
        <Route path="config/tools" element={<ToolManager />} />
        <Route path="config/quality-gates" element={<QualityGateEditor />} />
      </Route>
    </Routes>
  );
}
