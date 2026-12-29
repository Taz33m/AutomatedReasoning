const path = require('node:path')

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  turbopack: { root: path.resolve(__dirname, '..') },
  devIndicators: false,
  async rewrites() {
    const api = process.env.PROVER_URL ?? 'http://127.0.0.1:5000'
    return [{ source: '/api/:path*', destination: `${api}/api/:path*` }]
  },
}

module.exports = nextConfig
