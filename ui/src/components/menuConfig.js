// Menu structure for the right-click context menu.
// Each item can have:
//   - label: display text
//   - icon: emoji or text icon
//   - color: dot color
//   - action: function to call on click (leaf items only)
//   - children: sub-menu items (if present, it's a parent)
//   - divider: true adds a line above

export const CONTEXT_MENU = [
  {
    label: "Add Node",
    icon: "＋",
    color: "#a6e3a1",
    children: [
      {
        label: "Text",
        icon: "T",
        color: "#a6e3a1",
        action: { type: "add_node", nodeType: "text" },
      },
      {
        label: "Function",
        icon: "ƒ",
        color: "#89b4fa",
        children: [
          { label: "for", icon: "→", color: "#89b4fa", action: { type: "add_node", nodeType: "function", fn: "for" } },
          { label: "zip", icon: "→", color: "#89b4fa", action: { type: "add_node", nodeType: "function", fn: "zip" } },
          { label: "l (list)", icon: "→", color: "#89b4fa", action: { type: "add_node", nodeType: "function", fn: "l" } },
          { label: "r (repeat)", icon: "→", color: "#89b4fa", action: { type: "add_node", nodeType: "function", fn: "r" } },
          { label: "indent", icon: "→", color: "#89b4fa", action: { type: "add_node", nodeType: "function", fn: "indent" } },
          { label: "join", icon: "→", color: "#89b4fa", action: { type: "add_node", nodeType: "function", fn: "join" } },
          { label: "sv (set var)", icon: "→", color: "#89b4fa", action: { type: "add_node", nodeType: "function", fn: "sv" } },
        ],
      },
      {
        label: "Generator",
        icon: "⚙",
        color: "#f9e2af",
        children: [
          { label: "Color", icon: "🎨", color: "#f38ba8", action: { type: "add_node", nodeType: "generator", gen: "color" } },
          { label: "Slider", icon: "⇔", color: "#f9e2af", action: { type: "add_node", nodeType: "generator", gen: "slider" } },
          { label: "Random", icon: "🎲", color: "#f9e2af", action: { type: "add_node", nodeType: "generator", gen: "random" } },
          { label: "List Picker", icon: "☰", color: "#f9e2af", action: { type: "add_node", nodeType: "generator", gen: "list_picker" } },
        ],
      },
      {
        label: "Output",
        icon: "▶",
        color: "#f38ba8",
        action: { type: "add_node", nodeType: "output" },
      },
    ],
  },
  {
    label: "Add Comment",
    icon: "☐",
    color: "#6c7086",
    action: { type: "add_comment" },
  },
  {
    divider: true,
  },
  {
    label: "Settings",
    icon: "⚙",
    color: "#6c7086",
    action: { type: "open_settings" },
  },
];