import React from 'react';
import { useGraphStore } from '../store/graphStore.js';

export default function Sidebar() {
  const graph = useGraphStore((s) => s.graph);
  const collapsed = useGraphStore((s) => s.sidebarCollapsed);
  const toggleSidebar = useGraphStore((s) => s.toggleSidebar);
  const selectedNodeId = useGraphStore((s) => s.selectedNodeId);

  const nodeCount = graph.nodes.length;
  const commentCount = (graph.comments || []).length;
  const connectionCount = graph.nodes.reduce(
    (sum, n) => sum + Object.values(n.connections || {}).filter((c) => c?.node).length,
    0
  );

  if (collapsed) {
    return (
      <div className="sidebar" style={{ width: 48 }}>
        <div className="sidebar-header">
          <button onClick={toggleSidebar} style={{ background: 'none', border: 'none', color: '#cdd6f4', cursor: 'pointer', fontSize: 16 }}>
            ▶
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <span className="sidebar-title">pcore</span>
        <button onClick={toggleSidebar} style={{ background: 'none', border: 'none', color: '#6c7086', cursor: 'pointer', fontSize: 14 }}>
          ◀
        </button>
      </div>

      <div className="sidebar-section">
        <div className="sidebar-section-title">Stats</div>
        <div className="sidebar-item">
          <span className="dot" style={{ background: '#a6e3a1' }} />
          Nodes: {nodeCount}
        </div>
        <div className="sidebar-item">
          <span className="dot" style={{ background: '#89b4fa' }} />
          Connections: {connectionCount}
        </div>
        <div className="sidebar-item">
          <span className="dot" style={{ background: '#f9e2af' }} />
          Comments: {commentCount}
        </div>
      </div>

      <div className="sidebar-section">
        <div className="sidebar-section-title">Nodes</div>
        {graph.nodes.map((node) => (
          <div
            key={node.id}
            className="sidebar-item"
            style={node.id === selectedNodeId ? { background: '#313244' } : {}}
          >
            <span
              className="dot"
              style={{
                background:
                  node.type === 'text' ? '#a6e3a1' :
                  node.type === 'function' ? '#89b4fa' :
                  node.type === 'generator' ? '#f9e2af' :
                  '#f38ba8',
              }}
            />
            {node.id}
            <span style={{ marginLeft: 'auto', fontSize: 10, color: '#6c7086' }}>
              {node.type}
            </span>
          </div>
        ))}
      </div>

      <div className="sidebar-section">
        <div className="sidebar-section-title">Display Node</div>
        <div className="sidebar-item">
          <span className="dot" style={{ background: '#f38ba8' }} />
          {graph.display_node}
        </div>
      </div>
    </div>
  );
}