import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The Docker image needs a self-contained server; `npm start` does not.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
  // Stop `next dev` from writing instructions for AI tools into AGENTS.md.
  agentRules: false,
  experimental: { agentUpgrade: false },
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
