"use client";

import { useEffect, useRef } from "react";
import { Button } from "@/components/ui";
import { applicationIdentity as identity, applicationVersion } from "@/lib/application-identity";

export function AboutDetails() {
  return <div className="space-y-3 text-sm leading-6">
    <div>
      <p className="text-base font-semibold">{identity.name}</p>
      <p className="text-muted">Version {applicationVersion}</p>
    </div>
    <div>
      <p className="font-medium">{identity.brand}</p>
      <p className="text-muted">{identity.tagline}</p>
    </div>
    <div>
      <p>Copyright © {identity.copyright_year} {identity.copyright_holder}.</p>
      <p>{identity.rights_notice}</p>
    </div>
    <p className="text-muted">{identity.license_summary}</p>
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-link">
      <li><a href="/legal/license" className="underline" target="_blank" rel="noopener noreferrer">Application license</a></li>
      <li><a href="/legal/third-party-notices" className="underline" target="_blank" rel="noopener noreferrer">Third-party notices</a></li>
      <li><a href={identity.website} className="underline" target="_blank" rel="noopener noreferrer">Official website</a></li>
    </ul>
  </div>;
}

export function AboutDialog({ onClose }) {
  const dialog = useRef(null);
  useEffect(() => {
    const element = dialog.current;
    if (!element.open) element.showModal();
  }, []);

  return (
    <dialog ref={dialog} aria-labelledby="application-about-title" onClose={onClose}
      className="fixed inset-0 m-auto max-h-[calc(100dvh-2rem)] w-[min(calc(100vw-2rem),30rem)] overflow-y-auto rounded-xl border border-outline bg-panel p-5 text-foreground backdrop:bg-background/70">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 id="application-about-title" className="text-lg font-semibold">About</h2>
        <Button autoFocus onClick={() => dialog.current.close()}>Close</Button>
      </div>
      <AboutDetails />
    </dialog>
  );
}
