import { useCallback } from "react";
import ReactFlow, {
  addEdge,
  Background,
  Connection,
  Controls,
  Edge,
  MiniMap,
  Node,
  useEdgesState,
  useNodesState,
} from "reactflow";
import "reactflow/dist/style.css";

const initialNodes: Node[] = [
  {
    id: "start",
    position: { x: 80, y: 120 },
    data: { label: "Start" },
    type: "input",
  },
  { id: "scrape", position: { x: 300, y: 80 }, data: { label: "Capture" } },
  { id: "logic", position: { x: 540, y: 160 }, data: { label: "Farm Rules" } },
  {
    id: "push",
    position: { x: 780, y: 120 },
    data: { label: "Dispatch" },
    type: "output",
  },
];

const initialEdges: Edge[] = [
  { id: "start-scrape", source: "start", target: "scrape" },
  { id: "scrape-logic", source: "scrape", target: "logic" },
  { id: "logic-push", source: "logic", target: "push" },
];

export function WorkflowEditor() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((currentEdges) => addEdge(connection, currentEdges));
    },
    [setEdges],
  );

  const addNode = () => {
    setNodes((currentNodes) => [
      ...currentNodes,
      {
        id: `node-${currentNodes.length + 1}`,
        position: {
          x: 180 + currentNodes.length * 24,
          y: 280 + (currentNodes.length % 2) * 60,
        },
        data: { label: `Step ${currentNodes.length + 1}` },
      },
    ]);
  };

  return (
    <section className="dashboard-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Flow builder</p>
          <h2>Workflow Editor</h2>
          <p>Canvas kéo thả kiểu n8n / React Flow để dựng logic cho farm.</p>
        </div>
        <div className="toolbar">
          <button type="button" onClick={addNode}>
            Add block
          </button>
          <button type="button">Save draft</button>
          <button type="button">Run preview</button>
        </div>
      </header>

      <div className="surface workflow-wrap">
        <p style={{ marginTop: 0, color: "var(--muted)" }}>
          Kéo thả block, nối node và lưu workflow sang master backend.
        </p>
        <div className="workflow-canvas">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            fitView
          >
            <Background gap={16} />
            <MiniMap />
            <Controls />
          </ReactFlow>
        </div>
      </div>
    </section>
  );
}
