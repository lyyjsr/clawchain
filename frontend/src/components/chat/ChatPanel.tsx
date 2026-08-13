"use client";

import { useEffect, useRef } from "react";
import { Activity, ArrowUpRight, Braces, Globe2, MemoryStick, Sparkles } from "lucide-react";
import { useApp } from "@/lib/store";
import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";
import RetrievalCard from "./RetrievalCard";

export default function ChatPanel() {
  const {
    messages,
    currentSessionId,
    sessionError,
    currentAgentId,
    agents,
    runningSubagents,
    setInspectorTab,
    setInspectorPanelMode,
    locale,
    sendMessage,
  } = useApp();
  const bottomRef = useRef<HTMLDivElement>(null);
  const currentAgent = agents.find((agent: any) => agent.id === currentAgentId);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const openSubagents = () => {
    setInspectorTab("subagents");
    setInspectorPanelMode("docked");
  };

  const lastAssistantIdx = (() => {
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      if (messages[index].role === "assistant") return index;
    }
    return -1;
  })();

  const isEmpty = !currentSessionId || messages.length === 0;

  return (
    <div className="chat-workspace" data-testid="chat-panel">
      <header className="conversation-header">
        <div>
          <span className="eyebrow">{locale === "zh-CN" ? "实时会话" : "LIVE SESSION"}</span>
          <h1>{currentAgent?.name || "ClawChain"}</h1>
        </div>
        <div className="conversation-header__meta">
          <span><i className="status-beacon" />{locale === "zh-CN" ? "上下文已连接" : "CONTEXT ONLINE"}</span>
          <span>{currentSessionId ? currentSessionId.slice(0, 8).toUpperCase() : "NEW RUN"}</span>
        </div>
      </header>

      {runningSubagents.length > 0 && (
        <button type="button" className="subagent-alert" onClick={openSubagents}>
          <Activity />
          <span>{runningSubagents.length} {locale === "zh-CN" ? "个协作代理正在处理任务" : "collaborating agents are working"}</span>
          <ArrowUpRight />
        </button>
      )}

      {isEmpty ? (
        <div className="empty-workspace">
          <div className="empty-workspace__grid" aria-hidden="true" />
          <div className="empty-workspace__content animate-fade-in-up">
            <div className="signal-orbit" aria-hidden="true">
              <span className="signal-orbit__core"><Sparkles /></span>
              <i /><i /><i />
            </div>
            <span className="eyebrow">{locale === "zh-CN" ? "新的执行上下文" : "NEW EXECUTION CONTEXT"}</span>
            <h2>{locale === "zh-CN" ? "今天，要让代理完成什么？" : "What should your agent accomplish?"}</h2>
            <p>{currentAgent?.description || (locale === "zh-CN" ? "描述目标，ClawChain 会规划步骤、调用工具并持续汇报进度。" : "Describe the outcome. ClawChain will plan, use tools and report progress.")}</p>
            <div className="starter-grid">
              {[
                { icon: Braces, zh: "分析并改进这个代码库", en: "Improve this codebase" },
                { icon: Globe2, zh: "检索资料并整理成报告", en: "Research and write a brief" },
                { icon: MemoryStick, zh: "从历史记忆继续任务", en: "Continue from memory" },
              ].map(({ icon: Icon, zh, en }) => (
                <button key={en} type="button" onClick={() => sendMessage(locale === "zh-CN" ? zh : en)}>
                  <Icon />
                  <span>{locale === "zh-CN" ? zh : en}</span>
                  <ArrowUpRight />
                </button>
              ))}
            </div>
            {sessionError && <p className="empty-error">{sessionError}</p>}
          </div>
        </div>
      ) : (
        <div className="message-scroll">
          <div className="message-list">
            <div className="session-divider"><span>{locale === "zh-CN" ? "本次会话" : "THIS SESSION"}</span></div>
            {messages.map((message, index) => {
              const previous = index > 0 ? messages[index - 1] : null;
              const isContinuation = previous?.role === "assistant" && message.role === "assistant";
              return (
                <div key={message.id} className="animate-fade-in">
                  {message.retrievals && message.retrievals.length > 0 && (
                    <div className="mb-3"><RetrievalCard results={message.retrievals} /></div>
                  )}
                  <ChatMessage message={message} hideAvatar={isContinuation} isLast={index === lastAssistantIdx} />
                </div>
              );
            })}
            <div ref={bottomRef} />
          </div>
        </div>
      )}

      <ChatInput />
    </div>
  );
}
