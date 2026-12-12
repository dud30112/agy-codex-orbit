import { defineConfig, type Plugin } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

function katexWoff2OnlyPlugin(): Plugin {
  return {
    name: "katex-woff2-only",
    enforce: "pre",
    transform(code, id) {
      if (/katex(?:\.min)?\.css(?:$|\?)/.test(id)) {
        const stripped = code.replace(
          /,\s*url\((?:"|')?fonts\/[^)"']+\.(?:woff|ttf)(?:"|')?\)\s*format\("[^"]+"\)/g,
          "",
        );
        return { code: stripped, map: null };
      }
      return null;
    },
  };
}

export default defineConfig({
  plugins: [katexWoff2OnlyPlugin(), viteSingleFile()],
  build: {
    outDir: "../dist",
    emptyOutDir: true,
    cssCodeSplit: false,
    assetsInlineLimit: 100000000,
    rollupOptions: {
      input: "index.html",
      output: {
        inlineDynamicImports: true,
      },
    },
  },
});
