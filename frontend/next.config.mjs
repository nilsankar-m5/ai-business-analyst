import { readFileSync } from "node:fs";

const applicationVersion = readFileSync(new URL("../VERSION", import.meta.url), "utf8").trim();
const applicationIdentity = readFileSync(new URL("../APPLICATION.json", import.meta.url), "utf8");

/** @type {import('next').NextConfig} */
const nextConfig = {
  env: { NEXT_PUBLIC_APP_VERSION: applicationVersion, NEXT_PUBLIC_APP_IDENTITY: applicationIdentity },
  devIndicators: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
