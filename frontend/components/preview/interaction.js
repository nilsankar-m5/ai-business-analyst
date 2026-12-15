"use client";

import { useId, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ChevronDown, X } from "lucide-react";
import { Button } from "@/components/ui";
import { motionTransition } from "@/lib/motion-config";

function usePreviewTransition(name) {
  return motionTransition(name, useReducedMotion());
}

export function PreviewSelect({ label, options, value, onChange }) {
  const id = useId();
  const trigger = useRef(null);
  const [open, setOpen] = useState(false);
  const transition = usePreviewTransition("dropdown");

  function close() {
    setOpen(false);
    trigger.current?.focus({ preventScroll: true });
  }

  return (
    <div
      className="relative min-w-0"
      onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false); }}
      onKeyDown={event => {
        if (open && event.key === "Escape") {
          event.stopPropagation();
          close();
        }
      }}
    >
      <label id={`${id}-label`} htmlFor={id} className="mb-1.5 block text-xs font-medium text-muted">{label}</label>
      <button
        id={id}
        ref={trigger}
        type="button"
        aria-labelledby={`${id}-label ${id}-value`}
        aria-expanded={onChange ? open : undefined}
        aria-controls={open ? `${id}-options` : undefined}
        disabled={!onChange}
        onClick={() => setOpen(!open)}
        className="flex min-h-9 w-full items-center justify-between gap-2 rounded-lg border border-outline bg-shell px-3 py-1.5 text-left text-[13px] transition-colors motion-reduce:transition-none enabled:hover:bg-selected disabled:cursor-not-allowed disabled:text-muted"
      >
        <span id={`${id}-value`}>{value}</span>
        <ChevronDown size={15} className="shrink-0 text-muted" aria-hidden="true" />
      </button>
      <AnimatePresence>
        {open && (
          <motion.ul
            id={`${id}-options`}
            initial={{ opacity: 0, y: transition.duration ? -4 : 0 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={transition}
            className="absolute inset-x-0 top-full z-20 mt-1 rounded-lg border border-outline bg-shell p-1 shadow-lg"
          >
            {options.map(option => (
              <li key={option}>
                <button
                  type="button"
                  aria-pressed={option === value}
                  className="w-full rounded-md px-2 py-1.5 text-left text-[13px] transition-colors motion-reduce:transition-none hover:bg-panel aria-pressed:bg-selected"
                  onClick={() => { onChange(option); close(); }}
                >
                  {option}
                </button>
              </li>
            ))}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}

export function Expandable({ title, children, initiallyOpen = false }) {
  const id = useId();
  const [open, setOpen] = useState(initiallyOpen);
  const transition = usePreviewTransition("disclosure");
  return (
    <div className="border-t border-outline py-3">
      <h3 className="text-[13px] font-semibold">
        <button type="button" className="flex w-full items-center justify-between gap-3 text-left transition-colors motion-reduce:transition-none hover:text-link" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
          {title}
          <ChevronDown size={15} aria-hidden="true" className={`shrink-0 text-muted transition-transform motion-reduce:transition-none ${open ? "rotate-180" : ""}`} />
        </button>
      </h3>
      <div id={id}>
        <AnimatePresence initial={false}>
          {open && (
            <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={transition} className="overflow-hidden">
              <div className="pt-2 text-[13px] leading-[19px] text-muted">{children}</div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

export function PreviewDialog({ title, trigger, children }) {
  const id = useId();
  const dialog = useRef(null);
  const [open, setOpen] = useState(false);
  const transition = usePreviewTransition("dialog");

  return (
    <>
      <Button onClick={() => { dialog.current.showModal(); setOpen(true); }}>{trigger}</Button>
      <dialog ref={dialog} aria-labelledby={id} onClose={() => setOpen(false)} className="fixed inset-0 m-auto max-h-[85dvh] w-[min(90vw,34rem)] overflow-auto rounded-[10px] border border-outline bg-panel text-foreground backdrop:bg-background/75">
        {open && (
          <motion.div initial={{ opacity: 0, y: transition.duration ? 6 : 0 }} animate={{ opacity: 1, y: 0 }} transition={transition} className="space-y-4 p-5">
            <h2 id={id} className="text-lg font-semibold">{title}</h2>
            {children}
            <form method="dialog" className="flex justify-end">
              <button autoFocus className="min-h-9 rounded-lg border border-outline bg-shell px-4 text-[13px] font-semibold transition-colors motion-reduce:transition-none hover:bg-selected">Close</button>
            </form>
          </motion.div>
        )}
      </dialog>
    </>
  );
}

export function Notification({ message, error, onDismiss }) {
  const transition = usePreviewTransition("notification");
  return (
    <AnimatePresence initial={false}>
      {message && (
        <motion.div initial={{ opacity: 0, y: transition.duration ? 4 : 0 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={transition} className="flex items-start gap-2 rounded-lg border border-outline bg-shell p-3">
          <p role={error ? "alert" : "status"} className={`min-w-0 flex-1 break-words text-xs leading-5 ${error ? "text-red-300" : "text-muted"}`}>{message}</p>
          <button type="button" aria-label="Dismiss notification" className="shrink-0 rounded text-muted transition-colors hover:text-foreground motion-reduce:transition-none" onClick={onDismiss}><X size={16} aria-hidden="true" /></button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
