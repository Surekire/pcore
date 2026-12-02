import React from 'react';
import { Handle, Position } from 'reactflow';

const TYPE_COLORS = {
  text: 'text',
  function: 'function',
  generator: 'generator',
  output: 'output',
};

export default function PcoreNode({ id, data, selected }) {
  const inputPorts = Object.keys(data.connections || {}).filter(
    (k) => k !== 'arg0' || data.type === 'function'
  );
  // Show first 3 input ports max
  const visibleInputs = inputPorts.slice(0, 3);

  return (
    <div className={`pcore-node ${selected ? 'selected' : ''}`}>
      <div className="pcore-node-name">
        <span className={`pcore-node-type-badge ${TYPE_COLORS[data.type] || 'text'}`}>
          {data.type}
        </span>
        <span>{data.label}</span>
      </div>
      {data.content && (
        <div className="pcore-node-body">{data.content}</div>
      )}
      <div className="pcore-node-ports">
        <div className="pcore-node-port-labels">
          {visibleInputs.map((portId) => (
            <span key={portId}>◂ {portId}</span>
          ))}
          {inputPorts.length > 3 && (
            <span>+{inputPorts.length - 3} more</span>
          )}
        </div>
        {data.type !== 'output' && <span className="port-hint">▸ out</span>}
      </div>

      {/* Handles */}
      {inputPorts.map((portId) => (
        <Handle
          key={`in-${portId}`}
          type="target"
          position={Position.Left}
          id={portId}
        />
      ))}
      {data.type !== 'output' && (
        <Handle type="source" position={Position.Right} id="out" />
      )}
    </div>
  );
}