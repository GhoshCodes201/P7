/** @type {import('next').NextConfig} */
const apiUrl = process.env.API_URL ?? "http://localhost:8000";

const nextConfig = {
  reactStrictMode: true,
  transpilePackages: ["@p7/ui"],
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiUrl}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
