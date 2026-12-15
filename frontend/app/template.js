"use client";

import { useLayoutEffect, useRef } from "react";
import { useShellControls } from "@/components/shell-controls";
import { motionDurations, slideEase } from "@/lib/motion-config";

const entranceStyle = {
  "--route-duration": `${motionDurations.page}s`,
  "--route-ease": `cubic-bezier(${slideEase.join(", ")})`,
};

export default function RouteTemplate({ children }) {
  const { navigationReady } = useShellControls();
  const content = useRef(null);
  const prepared = useRef(false);

  useLayoutEffect(() => {
    if (prepared.current) return;
    prepared.current = true;

    // Next mounts this template with the incoming route segment.
    if (navigationReady.current) content.current.dataset.entering = "";
  }, [navigationReady]);

  return <div ref={content} className="route-content" style={entranceStyle}>{children}</div>;
}
