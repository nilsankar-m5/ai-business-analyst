import { readFileSync } from "node:fs";

const applicationVersion = readFileSync(new URL("../VERSION", import.meta.url), "utf8").trim();

/** @type {import('next').NextConfig} */
const nextConfig = {
  env: { NEXT_PUBLIC_APP_VERSION: applicationVersion },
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
