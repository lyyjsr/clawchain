# ClawChain Frontend

ClawChain 的 Next.js Web 客户端，提供对话工作区、Agent/会话切换、任务状态、
文件与技能检查面板，以及模型配置中心。

## 技术栈

- Next.js（App Router）+ React + TypeScript
- Tailwind CSS
- React Context + Hooks
- react-markdown + remark-gfm
- Monaco Editor
- Lucide React

## 开发运行

### 前置条件

- Node.js 20+
- 后端服务已启动（默认 `http://localhost:8002`）

### 启动

```bash
# 按锁文件安装依赖
npm ci

# 开发模式
npm run dev

# 生产构建
npm run build

# 生产预览
npm run start

# ESLint 检查
npm run lint
```

## 目录结构

```
frontend/
├── src/
│   ├── app/              # Next.js App Router 入口
│   │   ├── page.tsx      # 主页面
│   │   ├── layout.tsx    # 根布局
│   │   └── globals.css   # 全局样式
│   ├── components/       # React 组件
│   │   ├── chat/         # 对话与消息组件
│   │   ├── inspector/    # 文件、技能与运行状态面板
│   │   ├── layout/       # 侧边栏和工作区布局
│   │   ├── editor/       # 代码编辑器
│   │   └── skills/       # 技能管理组件
│   └── lib/              # API、状态、Hooks 与国际化
│       ├── api.ts        # API 客户端
│       ├── store.tsx     # 全局状态管理
│       ├── hooks/        # 自定义 Hooks
│       └── i18n/         # 中英文文案
├── package.json
├── tsconfig.json
├── tailwind.config.ts
└── postcss.config.mjs
```

## 核心组件

### ChatPanel
聊天主面板，处理消息展示、输入、流式输出

### InspectorPanel
侧边检查面板，支持文件浏览、技能管理、子 Agent 状态、审计日志等

### AppSidebar
左侧主导航，包含 Agent 与会话切换、任务入口、主题和语言设置。

### ConfigModal
配置中心弹窗，支持 Provider/模型配置

## 状态管理

使用 React Context (`AppProvider`) 统一管理：
- Agent 列表与切换
- 会话消息与流式状态
- Inspector 布局与文件操作
- 主题与国际化
- 技能热加载通知

## API 通信

所有后端请求封装在 `src/lib/api.ts`：
- SSE 流式对话 (`streamChat`)
- 中断对话 (`abortChat`)
- Agent/Session 管理
- 配置读写
- 文件读写
- 子 Agent 状态订阅

## 国际化

支持 `zh-CN` 和 `en-US`，配置文件位于 `src/lib/i18n/locales.ts`。
用户偏好存储在 `localStorage`。

## 主题

支持 `system` / `light` / `dark` 三种模式，使用 CSS 变量实现。

## 许可证

MIT
