import Link from "next/link";
import { AlertCircle, LoaderCircle } from "lucide-react";
import { useId } from "react";

const buttonStyles = {
  primary: "px-3.5 border-accent bg-accent text-white hover:brightness-110",
  secondary: "px-3.5 border-outline bg-panel text-foreground hover:bg-selected",
  icon: "size-9 shrink-0 border-outline bg-panel p-0 text-muted hover:text-foreground",
};

export function Button({ href, variant = "secondary", className = "", children, ...props }) {
  const styles = `inline-flex min-h-9 items-center justify-center gap-2 rounded-lg border text-[13px] font-semibold transition-[background-color,color,border-color,filter] duration-150 motion-reduce:transition-none enabled:active:brightness-95 disabled:cursor-not-allowed disabled:opacity-55 ${buttonStyles[variant]} ${className}`;

  if (href) return <Link href={href} className={styles} {...props}>{children}</Link>;

  return <button type="button" className={styles} {...props}>{children}</button>;
}

export function Card({ title, children, className = "" }) {
  return (
    <section className={`min-w-0 rounded-[10px] border border-outline bg-panel ${className}`}>
      {title && <h2 className="border-b border-outline px-5 py-4 text-lg leading-6 font-semibold">{title}</h2>}
      {children}
    </section>
  );
}

const dots = {
  ready: "bg-success",
  warning: "bg-warning",
  error: "bg-danger",
  neutral: "bg-muted",
};

export function StatusIndicator({ tone = "neutral", children }) {
  return (
    <span className="inline-flex items-center gap-2 text-xs text-muted">
      <span aria-hidden="true" className={`size-1.5 shrink-0 rounded-full ${dots[tone]}`} />
      {children}
    </span>
  );
}

export function PageHeading({ title, description, children }) {
  return (
    <header>
      <h1 className="text-[27px] leading-tight font-semibold sm:text-[36px] sm:leading-[46px]">{title}</h1>
      {description && <p className="mt-2 text-[15px] leading-[22px] text-muted">{description}</p>}
      {children && <div className="mt-7 flex flex-wrap gap-3">{children}</div>}
    </header>
  );
}

export function InputField({ label, description, error, id, ...props }) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const message = error || description;
  return (
    <div className="grid gap-1.5">
      <label htmlFor={inputId} className="text-xs font-medium text-muted">{label}</label>
      <input
        {...props}
        id={inputId}
        aria-describedby={message ? `${inputId}-message` : undefined}
        aria-invalid={error ? true : undefined}
        className="min-h-9 w-full rounded-lg border border-outline bg-shell px-3 text-[13px] aria-invalid:border-danger"
      />
      {message && <p id={`${inputId}-message`} className={`text-xs ${error ? "text-red-300" : "text-muted"}`}>{message}</p>}
    </div>
  );
}

export function Badge({ children }) {
  return <span className="inline-flex rounded-md bg-selected px-2 py-1 text-xs font-medium text-link">{children}</span>;
}

export function IconTile({ icon: Icon, className = "size-8" }) {
  return (
    <span className={`inline-grid shrink-0 place-items-center rounded-lg bg-selected text-link ${className}`}>
      <Icon size={18} aria-hidden="true" />
    </span>
  );
}

export function EmptyState({ icon, title, description }) {
  return (
    <div className="flex flex-col items-center gap-2 px-5 py-7 text-center">
      {icon && <IconTile icon={icon} className="size-10" />}
      <p className="text-[15px] font-semibold">{title}</p>
      {description && <p className="text-[13px] leading-[18px] text-muted">{description}</p>}
    </div>
  );
}

export function LoadingState({ children = "Loading…" }) {
  return (
    <p role="status" className="flex items-center gap-2 text-[13px] text-muted">
      <LoaderCircle size={16} aria-hidden="true" className="motion-safe:animate-spin" />
      {children}
    </p>
  );
}

export function ErrorState({ children }) {
  return (
    <p role="alert" className="flex items-start gap-2 text-xs leading-[18px] text-red-300">
      <AlertCircle size={16} aria-hidden="true" className="mt-px shrink-0" />
      {children}
    </p>
  );
}
