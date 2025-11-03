import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      { source: "/api/:path*", destination: "http://localhost:5000/api/:path*" },
      // Handle both with and without trailing slash
      { source: "/recommendations", destination: "http://localhost:5000/recommendations/" },
      { source: "/recommendations/:path*", destination: "http://localhost:5000/recommendations/:path*" },
    ];
  },
  // Increase timeout for API routes (image generation can take time)
  serverExternalPackages: [],
};

export default nextConfig;
