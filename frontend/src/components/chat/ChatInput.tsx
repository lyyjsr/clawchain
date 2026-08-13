"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { ArrowUp, Command, Paperclip, Square } from "lucide-react";
import { useApp } from "@/lib/store";

export default function ChatInput() {
  const { sendMessage, isStreaming, stopStreaming, t, locale } = useApp();
  const [text, setText] = useState("");
  const [showCommands, setShowCommands] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const commands = useMemo(() => [
    { cmd: "/new", desc: t.cmdNewDesc },
    { cmd: "/reset", desc: t.cmdResetDesc },
    { cmd: "/compact", desc: t.cmdCompactDesc },
    { cmd: "/help", desc: t.cmdHelpDesc },
    { cmd: "/status", desc: t.cmdStatusDesc },
    { cmd: "/context", desc: t.cmdContextDesc },
    { cmd: "/usage", desc: t.cmdUsageDesc },
    { cmd: "/think", desc: t.cmdThinkDesc },
    { cmd: "/model", desc: t.cmdModelDesc },
    { cmd: "/subagents", desc: t.cmdSubagentsDesc },
    { cmd: "/stop", desc: t.cmdStopDesc },
  ], [t]);
  const filteredCommands = useMemo(() => {
    if (!text.startsWith("/")) return [];
    return commands.filter((command) => command.cmd.startsWith(text.toLowerCase()));
  }, [text, commands]);

  const handleSubmit = useCallback(() => {
    if (!text.trim() || isStreaming) return;
    sendMessage(text.trim());
    setText("");
    setShowCommands(false);
    if (textareaRef.current) textareaRef.current.style.height = "auto";
  }, [text, isStreaming, sendMessage]);

  return (
    <div className="composer-wrap">
      {showCommands && filteredCommands.length > 0 && (
        <div className="command-menu dropdown-menu animate-scale-in">
          <div className="command-menu__title"><Command />{t.commandPaletteTitle}</div>
          {filteredCommands.map((command) => (
            <button key={command.cmd} type="button" className="dropdown-item" onClick={() => {
              setText(command.cmd);
              setShowCommands(false);
              textareaRef.current?.focus();
            }}>
              <code>{command.cmd}</code><span>{command.desc}</span>
            </button>
          ))}
        </div>
      )}

      <div className="composer">
        <button type="button" className="composer__utility" title={locale === "zh-CN" ? "添加上下文" : "Add context"}>
          <Paperclip />
        </button>
        <textarea
          ref={textareaRef}
          data-testid="chat-input"
          value={text}
          rows={1}
          placeholder={locale === "zh-CN" ? "描述目标，或输入 / 使用命令…" : "Describe an outcome, or type / for commands…"}
          onChange={(event) => {
            const value = event.target.value;
            setText(value);
            setShowCommands(value.startsWith("/") && value.length > 0);
            event.target.style.height = "auto";
            event.target.style.height = `${Math.min(event.target.scrollHeight, 168)}px`;
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              handleSubmit();
            }
            if (event.key === "Escape") setShowCommands(false);
          }}
          onFocus={() => text.startsWith("/") && setShowCommands(true)}
          onBlur={() => setTimeout(() => setShowCommands(false), 200)}
        />
        {isStreaming ? (
          <button type="button" className="composer__send is-stop" onClick={stopStreaming}><Square /></button>
        ) : (
          <button type="button" className="composer__send" data-testid="chat-send-btn" disabled={!text.trim()} onClick={handleSubmit}><ArrowUp /></button>
        )}
      </div>
      <div className="composer-footer">
        <span><Command /> / {locale === "zh-CN" ? "命令" : "COMMANDS"}</span>
        <span>ENTER {locale === "zh-CN" ? "发送" : "SEND"} · SHIFT + ENTER {locale === "zh-CN" ? "换行" : "NEW LINE"}</span>
      </div>
    </div>
  );
}
