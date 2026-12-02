import React from 'react';
import { useGraphStore } from './store/graphStore.js';
import Sidebar from './components/Sidebar.jsx';
import GraphCanvas from './components/GraphCanvas.jsx';
import OutputPanel from './components/OutputPanel.jsx';

export default function App() {
  const sidebarCollapsed = useGraphStore((s) => s.sidebarCollapsed);

  return (
    <div className={`app-layout ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
      <Sidebar />
      <div className="main-area">
        <div className="canvas-area">
          <GraphCanvas />
        </div>
        <OutputPanel />
      </div>
    </div>
  );
}