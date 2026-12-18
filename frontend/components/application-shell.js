"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, useReducedMotion } from "motion/react";
import { ChartNoAxesColumnIncreasing, ChevronRight, PanelLeftClose, PanelLeftOpen, Plug, Settings } from "lucide-react";
import { Button, IconTile, StatusIndicator } from "./ui";
import AiConnection from "./ai-connection";
import { AiConnectionState, connectionLabel, useAiConnection } from "./ai-state";
import { WorkspaceSelection } from "@/components/datasets/workspace-context";
import { ShellControlsContext } from "./shell-controls";
import { motionTransition } from "@/lib/motion-config";
import { getNavigationItem, navigation } from "@/lib/navigation";
import { applicationIdentity as identity, applicationVersion } from "@/lib/application-identity";
import { AboutDialog } from "./about";

const narrowQuery = "(width < 48rem)";

function subscribeToViewport(callback) {
  const query = window.matchMedia(narrowQuery);
  query.addEventListener("change", callback);
  return () => query.removeEventListener("change", callback);
}

function Sidebar({ pathname, collapsed, onToggle, onOpenConnection }) {
  const { status, error } = useAiConnection();
  const label = connectionLabel(status, error);
  const tone = status?.active_provider ? "ready" : error || status?.problem ? "warning" : "neutral";
  const ToggleIcon = collapsed ? PanelLeftOpen : PanelLeftClose;
  const toggleLabel = collapsed ? "Expand sidebar" : "Collapse sidebar";

  return (
    <aside className={`flex min-w-0 flex-col overflow-x-clip bg-shell px-4 pt-5 pb-6 md:sticky md:top-0 md:h-dvh ${collapsed ? "sticky top-0 h-dvh" : ""}`}>
      <div className={`flex items-center gap-2 ${collapsed ? "flex-col" : "px-1"}`}>
        <Link href="/" aria-label="AI Business Analyst home" title="AI Business Analyst home" className="flex min-w-0 items-center gap-2.5 rounded-lg">
          <IconTile icon={ChartNoAxesColumnIncreasing} />
          {!collapsed && <span className="text-sm font-semibold whitespace-nowrap">AI Business Analyst</span>}
        </Link>
        <Button
          variant="icon"
          className={`text-link hover:border-link/40 hover:bg-selected focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-link ${collapsed ? "mt-2 w-10" : "ml-auto size-7 min-h-7 border-transparent bg-transparent"}`}
          aria-label={toggleLabel}
          title={toggleLabel}
          aria-expanded={!collapsed}
          aria-controls="primary-navigation"
          onClick={onToggle}
        >
          <ToggleIcon size={16} aria-hidden="true" />
        </Button>
      </div>

      <nav id="primary-navigation" aria-label="Primary navigation" className={`min-h-0 flex-1 space-y-5 overflow-y-auto overscroll-contain py-1 ${collapsed ? "mt-8" : "mt-8 max-md:max-h-[50dvh]"}`}>
        {navigation.map(({ title, links }) => (
          <div key={title}>
            <p className={collapsed ? "sr-only" : "mb-1 px-3 text-[10px] leading-4 font-semibold tracking-[0.1em] text-muted uppercase"}>{title}</p>
            <ul className="space-y-0.5" aria-label={title}>
              {links.map(({ href, label, icon: Icon }) => (
                <li key={href}>
                  <Link
                    href={href}
                    aria-current={pathname === href ? "page" : undefined}
                    title={collapsed ? label : undefined}
                    className={`flex h-9 items-center gap-2.5 rounded-md text-[13px] font-medium text-muted outline-offset-[-2px] hover:bg-panel hover:text-foreground aria-[current=page]:bg-selected aria-[current=page]:font-semibold aria-[current=page]:text-foreground ${collapsed ? "justify-center" : "px-3"}`}
                  >
                    <Icon size={16} aria-hidden="true" className={pathname === href ? "shrink-0 text-link" : "shrink-0"} />
                    <span className={collapsed ? "sr-only" : undefined}>{label}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>

      <button
        type="button"
        onClick={onOpenConnection}
        aria-label="Open AI Connection"
        aria-haspopup="dialog"
        title={collapsed ? `AI Connection · ${label}` : undefined}
        className={`relative mt-3 flex shrink-0 items-center rounded-lg border border-outline bg-panel text-left text-muted transition-colors duration-150 hover:bg-selected motion-reduce:transition-none ${collapsed ? "h-10 justify-center" : "min-h-[68px] justify-between gap-3 px-3 py-2"}`}
      >
        {collapsed ? (
          <>
            <Plug size={18} aria-hidden="true" />
            <span className={`absolute top-1.5 right-1.5 size-1.5 rounded-full ${tone === "ready" ? "bg-success" : tone === "warning" ? "bg-warning" : "bg-muted"}`} aria-hidden="true" />
          </>
        ) : (
          <>
            <span className="grid gap-1">
              <span className="text-[13px] font-semibold text-foreground">AI Connection</span>
              <StatusIndicator tone={tone}>{label}</StatusIndicator>
            </span>
            <Settings size={18} aria-hidden="true" />
          </>
        )}
      </button>
    </aside>
  );
}

function Header({ item }) {
  return (
    <header className="flex h-16 items-center justify-between gap-3 border-b border-outline bg-shell px-4 sm:px-8">
      <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-2.5 text-[13px]">
        {item && (
          <>
            <span className="truncate text-muted">{item.group}</span>
            <ChevronRight size={14} aria-hidden="true" className="shrink-0 text-muted" />
          </>
        )}
        <span aria-current="page" className="truncate font-semibold">{item?.label ?? "Page not found"}</span>
      </nav>
      <Button href="/settings" variant="icon" aria-label="Settings" title="Settings">
        <Settings size={17} aria-hidden="true" />
      </Button>
    </header>
  );
}

function Footer({ onOpenAbout }) {
  return (
    <footer className="mx-4 mt-auto flex flex-wrap justify-between gap-x-4 gap-y-2 border-t border-outline pt-4 pb-8 text-xs leading-[18px] text-muted sm:mx-8 sm:pb-9">
      <div>
        <p className="font-medium">An initiative of {identity.brand}</p>
        <p className="mt-0.5">{identity.tagline}</p>
      </div>
      <div className="ml-auto min-w-0 text-right">
        <a href={identity.website} target="_blank" rel="noopener noreferrer" className="break-all text-link hover:underline">{identity.website}</a>
        <div className="mt-0.5 flex justify-end gap-2">
          <span>{applicationVersion}</span><span aria-hidden="true">|</span>
          <button type="button" aria-haspopup="dialog" className="text-link hover:underline" onClick={onOpenAbout}>About</button>
        </div>
      </div>
    </footer>
  );
}

export default function ApplicationShell({ children }) {
  return <AiConnectionState><Shell>{children}</Shell></AiConnectionState>;
}

function Shell({ children }) {
  const pathname = usePathname();
  const narrow = useSyncExternalStore(subscribeToViewport, () => window.matchMedia(narrowQuery).matches, () => false);
  const [preference, setPreference] = useState(null);
  const collapsed = preference ?? narrow;
  const reducedMotion = useReducedMotion();
  const [connectionOpen, setConnectionOpen] = useState(false);
  const [aboutOpen, setAboutOpen] = useState(false);
  const openConnection = () => setConnectionOpen(true);
  const navigationReady = useRef(false);

  useEffect(() => {
    navigationReady.current = true;
  }, []);

  return (
    <motion.div
      className="app-shell"
      data-collapsed={collapsed}
      initial={false}
      animate={{ "--sidebar-width": collapsed ? "72px" : "248px" }}
      transition={motionTransition("sidebar", reducedMotion)}
    >
      <a href="#main-content" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-10 focus:rounded-md focus:bg-accent focus:px-4 focus:py-2">
        Skip to content
      </a>
      <Sidebar pathname={pathname} collapsed={collapsed} onToggle={() => setPreference(!collapsed)} onOpenConnection={openConnection} />
      <div className="flex min-w-0 flex-col">
        <Header item={getNavigationItem(pathname)} />
        <main id="main-content" tabIndex={-1} className="min-w-0 overflow-x-clip px-4 pt-8 pb-12 sm:px-8">
          <ShellControlsContext.Provider value={{ collapsed, setCollapsed: setPreference, openConnection, navigationReady }}>
            <WorkspaceSelection>{children}</WorkspaceSelection>
          </ShellControlsContext.Provider>
        </main>
        <Footer onOpenAbout={() => setAboutOpen(true)} />
      </div>
      {connectionOpen && <AiConnection onClose={() => setConnectionOpen(false)} />}
      {aboutOpen && <AboutDialog onClose={() => setAboutOpen(false)} />}
    </motion.div>
  );
}
