import type { NextConfig } from "next";

const api = (process.env.OBS_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

const config: NextConfig = {
  // Coding-agent guidance lives in the repository root AGENTS.md.
  agentRules: false,
  devIndicators: false,
  experimental: { agentUpgrade: false, proxyTimeout: 180_000 },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
};

export default config;
