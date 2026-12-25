import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// 개발 서버에서도 운영(nginx)과 같은 /api 경로를 쓴다.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": { target: "http://localhost:8000", rewrite: (path) => path.replace(/^\/api/, "") } },
  },
});
