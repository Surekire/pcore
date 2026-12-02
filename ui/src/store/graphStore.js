import { create } from 'zustand';


function generateId(type, existingNodes) {
  const prefix = {
    text: 'text',
    function: 'fn',
    generator: 'gen',
    output: 'out',
  }[type] || 'node';
  let counter = 1;
  let id = `${prefix}_${counter}`;
  const ids = new Set(existingNodes.map((n) => n.id));
  while (ids.has(id)) {
    counter++;
    id = `${prefix}_${counter}`;
  }
  return id;
}


// Beispiel-Graph (entspricht dem test.pcore)
const initialGraph = {
  version: "0.1",
  name: "test_graph",
  display_node: "out",
  nodes: [
    {
      id: "names",
      type: "function",
      pos: { x: 50, y: 50 },
      props: { name: "l", text: "l(chris, jette, Falk, Steffan, Marcel, lotta)" },
      connections: { arg0: { literal: "chris" }, arg1: { literal: "jette" }, arg2: { literal: "Falk" }, arg3: { literal: "Steffan" }, arg4: { literal: "Marcel" }, arg5: { literal: "lotta" } },
    },
    {
      id: "directions",
      type: "function",
      pos: { x: 50, y: 220 },
      props: { name: "l", text: "l(up, down, left, right)" },
      connections: { arg0: { literal: "up" }, arg1: { literal: "down" }, arg2: { literal: "left" }, arg3: { literal: "right" } },
    },
    {
      id: "template",
      type: "text",
      pos: { x: 350, y: 100 },
      props: { text: "<p>@name goes @dir</p>" },
      connections: { name: null, dir: null },
    },
    {
      id: "inner",
      type: "function",
      pos: { x: 600, y: 100 },
      props: { name: "for", text: "for($template$, [dir], $directions$, \\n)" },
      connections: { arg0: { node: "template", waypoints: [] }, arg1: { literal: "[dir]" }, arg2: { node: "directions", waypoints: [] }, arg3: { literal: "\\n" } },
    },
    {
      id: "per_name",
      type: "text",
      pos: { x: 850, y: 100 },
      props: { text: "<div>\nindent($inner$,1)\n</div>" },
      connections: { inner: { node: "inner", waypoints: [] } },
    },
    {
      id: "out",
      type: "function",
      pos: { x: 1100, y: 100 },
      props: { name: "for", text: "for($per_name$, [name], $names$, \\n)" },
      connections: { arg0: { node: "per_name", waypoints: [] }, arg1: { literal: "[name]" }, arg2: { node: "names", waypoints: [] }, arg3: { literal: "\\n" } },
    },
  ],
  comments: [
    {
      id: "c1",
      pos: { x: 20, y: 20 },
      size: { w: 220, h: 280 },
      text: "Input Lists",
      color: "#585b70",
      node_ids: ["names", "directions"],
    },
    {
      id: "c2",
      pos: { x: 320, y: 60 },
      size: { w: 400, h: 130 },
      text: "Template + Loop",
      color: "#6c7086",
      node_ids: ["template", "inner"],
    },
  ],
};

// Derive edges from connections
function connectionsToEdges(nodes) {
  const edges = [];
  for (const node of nodes) {
    for (const [portId, conn] of Object.entries(node.connections || {})) {
      if (conn && conn.node) {
        edges.push({
          id: `${conn.node}->${node.id}:${portId}`,
          source: conn.node,
          target: node.id,
          sourceHandle: "out",
          targetHandle: portId,
          style: { stroke: '#89b4fa', strokeWidth: 2 },
        });
      }
    }
  }
  return edges;
}

// Convert graph nodes to React Flow nodes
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

// Convert graph comments to React Flow nodes (background layer)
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

export const useGraphStore = create((set, get) => ({
  graph: initialGraph,
  sidebarCollapsed: false,
  selectedNodeId: null,
  output: "",

  // Actions
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
    setNodePosition: (nodeId, pos) =>
    set((s) => ({
      graph: {
        ...s.graph,
        nodes: s.graph.nodes.map((n) => (n.id === nodeId ? { ...n, pos } : n)),
      },
    })),
  setCommentPosition: (commentId, pos) =>
    set((s) => ({
      graph: {
        ...s.graph,
        comments: s.graph.comments.map((c) => (c.id === commentId ? { ...c, pos } : c)),
      },
    })),
  selectNode: (nodeId) => set({ selectedNodeId: nodeId }),
  setOutput: (output) => set({ output }),
  setGraph: (graph) => set({ graph }),

  // Derived
  getFlowNodes: () => {
    const { graph } = get();
    return [...commentsToFlowNodes(graph.comments), ...graphToFlowNodes(graph.nodes)];
  },
  getFlowEdges: () => {
    const { graph } = get();
    return connectionsToEdges(graph.nodes);
  },


    // Node spawning
  addNode: (type, pos, extra = {}) =>
    set((s) => {
      const id = generateId(type, s.graph.nodes);
      const node = {
        id,
        type,
        pos,
        props: extra.props || {},
        connections: extra.connections || {},
      };
      return {
        graph: {
          ...s.graph,
          nodes: [...s.graph.nodes, node],
        },
      };
    }),

  addComment: (pos) =>
    set((s) => {
      const id = `c_${Date.now()}`;
      const comment = {
        id,
        pos,
        size: { w: 250, h: 150 },
        text: "New Comment",
        color: "#585b70",
        node_ids: [],
      };
      return {
        graph: {
          ...s.graph,
          comments: [...(s.graph.comments || []), comment],
        },
      };
    }),
}));