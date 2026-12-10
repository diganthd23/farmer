/** @type {import('next').NextConfig} */
const rawBackend = process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8001";
const backendUrl = rawBackend.startsWith("http") ? rawBackend : `https://${rawBackend}`;

const nextConfig = {
  reactStrictMode: true,
  images: {
    unoptimized: true
  },
  async rewrites() {
    return [
      {
        source: "/api-proxy/:path*",
        destination: `${backendUrl}/:path*`
      }
    ];
  }
};

export default nextConfig;
