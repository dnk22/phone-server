import { useState } from "react";
import { DeviceList } from "./pages/DeviceList";
import { WorkflowEditor } from "./pages/WorkflowEditor";

const tabs = [
  { id: "devices", label: "Device List" },
  { id: "workflow", label: "Workflow Editor" },
] as const;

type TabId = (typeof tabs)[number]["id"];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>("devices");

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <p className="eyebrow">k20-farm-monorepo</p>
          <h1>Operations console</h1>
          <p className="sidebar-copy">
            Dashboard realtime cho farm, luồng lệnh, và trạng thái thiết bị.
          </p>
        </div>

        <nav className="tab-list" aria-label="Navigation tabs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={
                tab.id === activeTab ? "tab-button active" : "tab-button"
              }
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </aside>

      <main className="main-panel">
        {activeTab === "devices" ? <DeviceList /> : <WorkflowEditor />}
      </main>
    </div>
  );
}
