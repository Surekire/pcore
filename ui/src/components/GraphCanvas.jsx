import React, { useCallback, useEffect, useMemo, useState } from 'react';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  MarkerType,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { useGraphStore } from '../store/graphStore.js';
import PcoreNode from './PcoreNode.jsx';
import CommentNode from './CommentNode.jsx';
import ContextMenu from './ContextMenu.jsx';
import { CONTEXT_MENU } from './menuConfig.js';

const nodeTypes = {
  pcore: PcoreNode,
  comment: CommentNode,
};

const defaultEdgeOptions = {
  type: 'smoothstep',
  markerEnd: {
    type: MarkerType.ArrowClosed,
    color: '#89b4fa',
    width: 16,
    height: 16,
  },
};

function connectionsToEdges(nodes) {
  const edges = [];
  for (const node of nodes) {
    for (const [portId, conn] of Object.entries(node.connections || {})) {
      if (conn && conn.node) {
        edges.push({
          id: `${conn.node}->${node.id}:${portId}`,
          source: conn.node,
          target: node.id,
          sourceHandle: 'out',
          targetHandle: portId,
          style: { stroke: '#89b4fa', strokeWidth: 2 },
        });
      }
    }
  }
  return edges;
}

function graphToFlowNodes(nodes) {
  return nodes.map((node) => ({
    id: node.id,
    type: 'pcore',
    position: node.pos,
    data: {
      label: node.id,
      type: node.type,
      content: node.props?.text || '',
      connections: node.connections || {},
    },
  }));
}

function commentsToFlowNodes(comments) {
  return (comments || []).map((c) => ({
    id: c.id,
    type: 'comment',
    position: c.pos,
    data: {
      label: c.text,
      color: c.color,
      width: c.size.w,
      height: c.size.h,
    },
    style: {
      width: c.size.w,
      height: c.size.h,
    },
  }));
}

export default function GraphCanvas() {
  const graph = useGraphStore((s) => s.graph);
  const setNodePosition = useGraphStore((s) => s.setNodePosition);
  const setCommentPosition = useGraphStore((s) => s.setCommentPosition);
  const selectNode = useGraphStore((s) => s.selectNode);
  const addNode = useGraphStore((s) => s.addNode);
  const addComment = useGraphStore((s) => s.addComment);

  const [menuState, setMenuState] = useState(null); // { x, y, position }

  const initialNodes = useMemo(() => {
    return [...commentsToFlowNodes(graph.comments), ...graphToFlowNodes(graph.nodes)];
  }, [graph]);

  const initialEdges = useMemo(() => {
    return connectionsToEdges(graph.nodes);
  }, [graph]);

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  useEffect(() => {
    setNodes(initialNodes);
  }, [initialNodes]);

  useEffect(() => {
    setEdges(initialEdges);
  }, [initialEdges]);

  const onNodeDragStop = useCallback(
    (event, node) => {
      if (node.type === 'pcore') {
        setNodePosition(node.id, node.position);
      } else if (node.type === 'comment') {
        setCommentPosition(node.id, node.position);
      }
    },
    [setNodePosition, setCommentPosition]
  );

  const onNodeClick = useCallback(
    (event, node) => {
      if (node.type === 'pcore') {
        selectNode(node.id);
      }
    },
    [selectNode]
  );

  // Right-click handler
  const onPaneClick = useCallback(
    (event) => {
      // Only respond to right-click
      if (event.button === 2) {
        const x = event.clientX;
        const y = event.clientY;
        // Convert screen coords to flow coords for node placement
        const { x: flowX, y: flowY } = event;
        setMenuState({ x, y, flowPosition: { x: flowX, y: flowY } });
      }
    },
    []
  );

  const onContextMenu = useCallback(
    (event) => {
      event.preventDefault();
      const x = event.clientX;
      const y = event.clientY;
      setMenuState({ x, y, flowPosition: { x, y } });
    },
    []
  );

  // Handle menu actions
  const handleMenuAction = useCallback(
    (action, menuPosition) => {
      if (action.type === 'add_node') {
        // Convert screen position to flow position
        // For now, use a rough offset (React Flow handles this internally)
        const flowPos = {
          x: menuPosition.flowPosition.x - 70,
          y: menuPosition.flowPosition.y - 30,
        };

        const nodeType = action.nodeType;
        const props = {};
        const connections = {};

        if (nodeType === 'text') {
          props.text = '';
          connections.out = null;
        } else if (nodeType === 'function') {
          props.name = action.fn || 'for';
          props.text = `${action.fn || 'for'}(...)`;
        } else if (nodeType === 'generator') {
          props.generator = action.gen || 'slider';
          props.value = action.gen === 'color' ? '#000000' : 0;
          props.options =
            action.gen === 'slider'
              ? { min: 0, max: 100, step: 1 }
              : action.gen === 'color'
              ? { format: 'hex', show_alpha: true }
              : action.gen === 'random'
              ? { type: 'int', min: 1, max: 100, seed: 42 }
              : {};
        } else if (nodeType === 'output') {
          props.format = 'plain';
          props.preview = true;
          connections.in = null;
        }

        addNode(nodeType, flowPos, { props, connections });
      } else if (action.type === 'add_comment') {
        const flowPos = {
          x: menuPosition.flowPosition.x,
          y: menuPosition.flowPosition.y,
        };
        addComment(flowPos);
      }
    },
    [addNode, addComment]
  );

  const closeMenu = useCallback(() => setMenuState(null), []);

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative' }} onContextMenu={onContextMenu}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeDragStop={onNodeDragStop}
        onNodeClick={onNodeClick}
        onPaneClick={onPaneClick}
        nodeTypes={nodeTypes}
        defaultEdgeOptions={defaultEdgeOptions}
        fitView
        panOnDrag
        zoomOnScroll
        deleteKeyCode={['Backspace', 'Delete']}
        style={{ background: '#1e1e2e' }}
      >
        <Background color="#45475a" gap={20} size={1} />
        <Controls position="bottom-left" />
        <MiniMap
          position="bottom-right"
          backgroundColor="#181825"
          color="#89b4fa"
          maskColor="rgba(30, 30, 46, 0.7)"
        />
      </ReactFlow>

      {menuState && (
        <ContextMenu
          position={menuState}
          items={CONTEXT_MENU}
          onAction={handleMenuAction}
          onClose={closeMenu}
        />
      )}
    </div>
  );
}