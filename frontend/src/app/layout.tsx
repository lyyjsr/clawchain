import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/lib/store";
export const metadata: Metadata = {
    title: "ClawChain — Agent Operating System",
    description: "A focused workspace for building, running and supervising AI agents.",
};
export default function RootLayout({ children }: {
    children: React.ReactNode;
}) {
    return (<html lang="zh-CN">
      <body className="antialiased">
        <AppProvider>{children}</AppProvider>
      </body>
    </html>);
}
