import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// GitHub Pages 체험판. 주소가 하위 경로라서 파일을 상대 경로로 부른다.
export default defineConfig({
  root: "demo",
  base: "./",
  publicDir: "../public",
  plugins: [react()],
  build: { outDir: "../dist-demo", emptyOutDir: true },
});
