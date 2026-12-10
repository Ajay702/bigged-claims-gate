import { spawn } from "node:child_process";
import path from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Dev-only endpoint: POST /api/check {product, script} runs the real Python engine
// (python3 -m claimsgate check --json). The built site falls back to precomputed results.
function claimsGateApi(): Plugin {
  return {
    name: "claimsgate-api",
    configureServer(server) {
      server.middlewares.use("/api/check", (req, res) => {
        if (req.method !== "POST") {
          res.statusCode = 405;
          res.end();
          return;
        }
        let body = "";
        req.on("data", (c) => (body += c));
        req.on("end", () => {
          let payload: { product?: string; script?: string };
          try {
            payload = JSON.parse(body);
          } catch {
            res.statusCode = 400;
            res.end(JSON.stringify({ error: "Request body is not JSON." }));
            return;
          }
          const product = String(payload.product ?? "");
          if (!/^[a-z0-9_]+$/.test(product)) {
            res.statusCode = 400;
            res.end(JSON.stringify({ error: "Unknown product." }));
            return;
          }
          const py = spawn("python3", ["-m", "claimsgate", "check", "--product", product, "--json", "-"], {
            cwd: path.resolve(__dirname),
          });
          let out = "";
          let err = "";
          py.stdout.on("data", (d) => (out += d));
          py.stderr.on("data", (d) => (err += d));
          py.on("error", () => {
            res.statusCode = 500;
            res.end(JSON.stringify({ error: "python3 was not found on this machine." }));
          });
          py.on("close", (code) => {
            res.setHeader("Content-Type", "application/json");
            if (code !== 0) {
              res.statusCode = 500;
              res.end(JSON.stringify({ error: err.split("\n").filter(Boolean).slice(-1)[0] ?? "Engine failed." }));
              return;
            }
            res.end(out);
          });
          py.stdin.end(String(payload.script ?? "").slice(0, 5000).replace(/\n{2,}/g, "\n"));
        });
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), claimsGateApi()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
});
