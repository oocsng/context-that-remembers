import { serve } from "@hono/node-server";
import { app } from "./app";
import { env } from "./env";

serve({ fetch: app.fetch, hostname: "127.0.0.1", port: env.port }, (info) => console.log(`redraw sidecar on http://${info.address}:${info.port}`));
