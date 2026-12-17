import createNextIntlPlugin from "next-intl/plugin";

const withNextIntl = createNextIntlPlugin();

/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    // Webcam snapshots go through /api/webcams/[id]/snapshot, then are
    // resized and cached by the image optimizer.
    localPatterns: [{ pathname: "/api/webcams/**" }, { pathname: "/logos/**" }],
    minimumCacheTTL: 600,
  },
};

export default withNextIntl(nextConfig);
