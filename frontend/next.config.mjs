const upstream = (process.env.DHABA_AUTH_UPSTREAM || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000")
  .replace(/\/$/, "");

export default {
  ...(process.env.NEXT_BUILD_CPUS ? { experimental: { cpus: Number(process.env.NEXT_BUILD_CPUS) } } : {}),
  async rewrites() {
    return [{ source: "/auth/:path*", destination: `${upstream}/auth/:path*` }];
  },
};
