/** @type {import('next').NextConfig} */
const config = {
  devIndicators: false,
  async rewrites() {
    return [{ source: '/api/studio/:path*', destination: 'http://127.0.0.1:8765/v1/:path*' }];
  },
};
export default config;
