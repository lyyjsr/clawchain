"use client";

import { useEffect, useRef } from "react";
import { PanelRightOpen } from "lucide-react";
import * as api from "@/lib/api";
import { useApp } from "@/lib/store";
import Navbar from "@/components/layout/Navbar";
import ChatPanel from "@/components/chat/ChatPanel";
import InspectorPanel from "@/components/editor/InspectorPanel";
import ConfigModal from "@/components/layout/ConfigModal";
import ApprovalModal from "@/components/layout/ApprovalModal";
import ResizeHandle from "@/components/layout/ResizeHandle";

export default function HomePage() {
  const {
    loadAgents,
    loadMainSession,
    inspectorWidth,
    setInspectorWidth,
    inspectorPanelMode,
    setInspectorPanelMode,
    uiNotice,
    clearNotice,
    sessionError,
    setShowConfigModal,
    showNotice,
  } = useApp();
  const initCheckedRef = useRef(false);

  useEffect(() => {
    loadAgents();
    loadMainSession();
  }, [loadAgents, loadMainSession]);

  useEffect(() => {
    if (initCheckedRef.current) return;
    initCheckedRef.current = true;
    api.fetchInitStatus().then((status) => {
      if (!status.config_ready) {
        setShowConfigModal(true);
        showNotice({ kind: "info", text: "检测到尚未完成初始化，请先在配置中心添加 Provider 并设置默认模型。" });
      }
    }).catch(() => {});
  }, [setShowConfigModal, showNotice]);

  useEffect(() => {
    if (!uiNotice) return;
    const timer = setTimeout(() => clearNotice(), 3500);
    return () => clearTimeout(timer);
  }, [uiNotice, clearNotice]);

  return (
    <div className="app-shell">
      <Navbar />
      <ConfigModal />
      <ApprovalModal />

      {uiNotice && <div className={`toast toast--${uiNotice.kind} animate-slide-in-left`}>{uiNotice.text}</div>}

      <main className="workspace-stage">
        {sessionError && <div className="session-error">{sessionError}</div>}
        <div className="workspace-canvas">
          <section className="conversation-pane">
            <ChatPanel />
          </section>

          {inspectorPanelMode === "docked" && (
            <>
              <ResizeHandle onResize={(delta) => setInspectorWidth(Math.max(320, inspectorWidth - delta))} />
              <aside className="inspector-pane" style={{ width: inspectorWidth, minWidth: 320 }}>
                <InspectorPanel />
              </aside>
            </>
          )}

          {inspectorPanelMode === "overlay" && (
            <aside
              className="inspector-overlay is-open"
              style={{ width: inspectorWidth, minWidth: 320 }}
            >
              <InspectorPanel />
            </aside>
          )}

          {inspectorPanelMode === "hidden" && (
            <button className="inspector-reopen" title="展开运行面板" onClick={() => setInspectorPanelMode("docked")}>
              <PanelRightOpen />
              <span>OPEN CONTROL</span>
            </button>
          )}
        </div>
      </main>
    </div>
  );
}
