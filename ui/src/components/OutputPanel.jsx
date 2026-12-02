import React from 'react';
import { useGraphStore } from '../store/graphStore.js';

export default function OutputPanel() {
  const output = useGraphStore((s) => s.output);
  const graph = useGraphStore((s) => s.graph);

  return (
    <div className="output-panel">
      <div className="output-header">
        <span>Output</span>
        <span style={{ fontSize: 10, color: '#45475a' }}>
          node: {graph.display_node}
        </span>
      </div>
      <div className="output-content">
        {output || "No output yet. Connect to backend to evaluate."}
      </div>
    </div>
  );
}