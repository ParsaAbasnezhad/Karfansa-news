import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve("dist");
const backend = "http://localhost:8010";
const port = 4174;
const mime = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".webp": "image/webp",
  ".woff2": "font/woff2",
};

http.createServer(async (request, response) => {
  try {
    const url = new URL(request.url || "/", "http://localhost:" + port);
    if (url.pathname.startsWith("/api/") || url.pathname === "/catalog" || url.pathname === "/catalog/") {
      const upstream = await fetch(backend + url.pathname + url.search);
      response.writeHead(upstream.status, {
        "content-type": upstream.headers.get("content-type") || "application/octet-stream",
        "cache-control": upstream.headers.get("cache-control") || "no-store",
      });
      response.end(Buffer.from(await upstream.arrayBuffer()));
      return;
    }
    const file = path.resolve(root, "." + decodeURIComponent(url.pathname === "/" ? "/index.html" : url.pathname));
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      response.writeHead(404); response.end(); return;
    }
    response.writeHead(200, { "content-type": mime[path.extname(file)] || "application/octet-stream" });
    fs.createReadStream(file).pipe(response);
  } catch (error) {
    response.writeHead(500); response.end(String(error));
  }
}).listen(port, "127.0.0.1", () => console.log("Catalog production preview listening on " + port));
