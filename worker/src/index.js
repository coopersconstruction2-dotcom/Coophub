export default {
  async fetch(request, env) {
    const auth = request.headers.get("Authorization") || "";
    if (!env.SYNC_TOKEN || auth !== `Bearer ${env.SYNC_TOKEN}`) {
      return new Response("Unauthorized", { status: 401 });
    }

    const url = new URL(request.url);
    const key = url.pathname.replace(/^\/+/, "");
    if (!key) {
      return new Response("Missing snapshot key", { status: 400 });
    }

    if (request.method === "PUT") {
      const body = await request.text();
      await env.COOP_BUCKET.put(key, body, {
        httpMetadata: { contentType: "application/json" },
      });
      return new Response(JSON.stringify({ ok: true, key }), {
        headers: { "Content-Type": "application/json" },
      });
    }

    if (request.method === "GET") {
      const obj = await env.COOP_BUCKET.get(key);
      if (!obj) return new Response("Not found", { status: 404 });
      return new Response(obj.body, {
        headers: { "Content-Type": "application/json" },
      });
    }

    return new Response("Method not allowed", { status: 405 });
  },
};
