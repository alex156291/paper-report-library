import { createServer } from "node:http";
import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const root = new URL("../", import.meta.url);
const port = Number(process.argv[2] ?? 4173);
const mime = {
  html: "text/html; charset=utf-8",
  css: "text/css; charset=utf-8",
  js: "text/javascript; charset=utf-8",
  json: "application/json; charset=utf-8",
  png: "image/png",
};

function sitePath(pathname) {
  if (pathname === "/") return "index.html";
  const match = pathname.match(/(?:^|\/)(index\.html|assets\/(?:site\.css|index\.js|reports\/[\w-]+\/[\w-]+\.png)|reports\/[\w-]+\.html|data\/reports\.public\.json)$/);
  return match?.[1];
}

createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url, "http://localhost").pathname;
    const relative = sitePath(pathname);
    if (!relative) {
      response.writeHead(404).end();
      return;
    }
    const path = fileURLToPath(new URL(relative, root));
    const file = await stat(path);
    response.writeHead(200, {
      "Content-Type": mime[relative.split(".").pop()],
      "Content-Length": file.size,
      "Cache-Control": "no-store",
    });
    if (request.method === "HEAD") {
      response.end();
    } else {
      createReadStream(path).on("error", () => response.destroy()).pipe(response);
    }
  } catch {
    response.writeHead(404).end();
  }
}).listen(port, "127.0.0.1", () => {
  console.log("本機預覽 http://127.0.0.1:" + port + "/");
});
