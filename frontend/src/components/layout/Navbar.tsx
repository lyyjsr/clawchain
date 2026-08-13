"use client";

import { useEffect, useRef, useState } from "react";
import {
  Activity,
  Bot,
  ChevronDown,
  Files,
  HeartPulse,
  Languages,
  Moon,
  Settings,
  Sparkles,
  Sun,
  TerminalSquare,
  Users,
  Zap,
} from "lucide-react";
import * as api from "@/lib/api";
import { useApp } from "@/lib/store";
import type { Locale } from "@/lib/i18n/locales";

export default function Navbar() {
  const {
    agents,
    currentAgentId,
    switchAgent,
    currentModel,
    setShowConfigModal,
    theme,
    setTheme,
    isStreaming,
    runningSubagents,
    lastUsage,
    locale,
    setLocale,
    setInspectorTab,
    setInspectorPanelMode,
  } = useApp();
  const [showAgentMenu, setShowAgentMenu] = useState(false);
  const [showUtilityMenu, setShowUtilityMenu] = useState(false);
  const agentMenuRef = useRef<HTMLDivElement>(null);
  const utilityMenuRef = useRef<HTMLDivElement>(null);
  const currentAgent = agents.find((agent: any) => agent.id === currentAgentId);

  useEffect(() => {
    const closeMenus = (event: MouseEvent) => {
      const target = event.target as Node;
      if (agentMenuRef.current && !agentMenuRef.current.contains(target)) setShowAgentMenu(false);
      if (utilityMenuRef.current && !utilityMenuRef.current.contains(target)) setShowUtilityMenu(false);
    };
    document.addEventListener("mousedown", closeMenus);
    return () => document.removeEventListener("mousedown", closeMenus);
  }, []);

  const openInspector = (tab: "files" | "skills" | "subagents" | "heartbeat") => {
    setInspectorTab(tab);
    setInspectorPanelMode("docked");
  };

  const navItems = [
    { label: locale === "zh-CN" ? "工作台" : "Workspace", icon: TerminalSquare, active: true },
    { label: locale === "zh-CN" ? "文件" : "Files", icon: Files, tab: "files" as const },
    { label: locale === "zh-CN" ? "技能" : "Skills", icon: Sparkles, tab: "skills" as const },
    { label: locale === "zh-CN" ? "子代理" : "Subagents", icon: Users, tab: "subagents" as const },
    { label: locale === "zh-CN" ? "自动运行" : "Automations", icon: HeartPulse, tab: "heartbeat" as const },
  ];

  return (
    <aside className="workspace-nav">
      <div className="brand-lockup">
        <div className="brand-mark" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
        <div className="brand-copy">
          <strong>CLAWCHAIN</strong>
          <small>AGENT OPERATING SYSTEM</small>
        </div>
      </div>

      <div className="agent-switcher" ref={agentMenuRef}>
        <button type="button" onClick={() => setShowAgentMenu((value) => !value)}>
          <span className="agent-avatar"><Bot /></span>
          <span className="agent-meta">
            <small>{locale === "zh-CN" ? "当前代理" : "Active agent"}</small>
            <strong>{currentAgent?.name || currentAgentId}</strong>
          </span>
          <ChevronDown className={showAgentMenu ? "rotate-180" : ""} />
        </button>
        {showAgentMenu && (
          <div className="dropdown-menu nav-dropdown animate-scale-in">
            {agents.map((agent: any) => (
              <button
                key={agent.id}
                type="button"
                className={`dropdown-item ${agent.id === currentAgentId ? "dropdown-item--active" : ""}`}
                onClick={() => {
                  switchAgent(agent.id);
                  setShowAgentMenu(false);
                }}
              >
                <Bot className="w-4 h-4" />
                <span className="min-w-0">
                  <strong className="block truncate">{agent.name || agent.id}</strong>
                  {agent.description && <small className="block truncate">{agent.description}</small>}
                </span>
              </button>
            ))}
          </div>
        )}
      </div>

      <nav className="primary-nav" aria-label="Primary">
        <p>{locale === "zh-CN" ? "控制面板" : "Control"}</p>
        {navItems.map(({ label, icon: Icon, tab, active }) => (
          <button
            key={label}
            type="button"
            className={active ? "is-active" : ""}
            onClick={() => tab && openInspector(tab)}
          >
            <Icon />
            <span>{label}</span>
            {label.includes("代理") || label === "Subagents" ? runningSubagents.length > 0 && <em>{runningSubagents.length}</em> : null}
          </button>
        ))}
      </nav>

      <div className="nav-spacer" />

      <div className="runtime-card">
        <div className="runtime-card__head">
          <span className={`status-beacon ${isStreaming ? "is-busy" : ""}`} />
          <span>{isStreaming ? (locale === "zh-CN" ? "正在运行" : "Running") : (locale === "zh-CN" ? "系统就绪" : "System ready")}</span>
          <Activity />
        </div>
        <div className="runtime-card__model">
          <Zap />
          <span>{currentModel?.name || (locale === "zh-CN" ? "选择模型" : "Select model")}</span>
        </div>
        {lastUsage && (
          <div className="runtime-card__usage">
            <span>{lastUsage.input_tokens ? `${(lastUsage.input_tokens / 1000).toFixed(1)}k IN` : "— IN"}</span>
            <span>{lastUsage.output_tokens ? `${(lastUsage.output_tokens / 1000).toFixed(1)}k OUT` : "— OUT"}</span>
          </div>
        )}
      </div>

      <div className="nav-utilities" ref={utilityMenuRef}>
        <button type="button" onClick={() => setShowUtilityMenu((value) => !value)}>
          <Settings />
          <span>{locale === "zh-CN" ? "偏好设置" : "Preferences"}</span>
          <ChevronDown className={showUtilityMenu ? "rotate-180" : ""} />
        </button>
        {showUtilityMenu && (
          <div className="dropdown-menu nav-dropdown nav-dropdown--up animate-scale-in">
            <button className="dropdown-item" type="button" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
              {theme === "dark" ? <Sun /> : <Moon />}
              <span>{theme === "dark" ? (locale === "zh-CN" ? "切换到亮色" : "Use light theme") : (locale === "zh-CN" ? "切换到深色" : "Use dark theme")}</span>
            </button>
            <button className="dropdown-item" type="button" onClick={() => {
              const next: Locale = locale === "zh-CN" ? "en-US" : "zh-CN";
              setLocale(next);
              api.updateConfig({ app: { locale: next } }).catch(() => {});
            }}>
              <Languages />
              <span>{locale === "zh-CN" ? "Switch to English" : "切换到中文"}</span>
            </button>
            <button className="dropdown-item" type="button" onClick={() => setShowConfigModal(true)}>
              <Settings />
              <span>{locale === "zh-CN" ? "全部设置" : "All settings"}</span>
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}
