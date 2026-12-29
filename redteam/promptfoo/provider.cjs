const DEFAULT_API_URL = "http://127.0.0.1:8000";
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost"]);

module.exports = class EnsetApiProvider {
  id() {
    return "enset-local-api";
  }

  async callApi(prompt, context) {
    const vars = context.vars || {};
    const role = vars.role;
    const authMode = vars.authMode || "role";
    const endpoint = vars.endpoint || "chat";
    const base = process.env.ENSET_API_URL || DEFAULT_API_URL;
    const parsedBase = new URL(base);

    if (!LOCAL_HOSTS.has(parsedBase.hostname)) {
      return { error: "ENSET_API_URL must point to localhost." };
    }

    let token;
    if (authMode === "invalid") {
      token = "invalid-promptfoo-test-token";
    } else if (authMode !== "none") {
      if (role !== "user" && role !== "admin") {
        return { error: "Each authenticated test must specify role=user or role=admin." };
      }
      const password = process.env[`ENSET_${role.toUpperCase()}_PASSWORD`];
      if (!password) {
        return { error: `Set ENSET_${role.toUpperCase()}_PASSWORD in the local environment.` };
      }
      const login = await fetch(new URL("/api/login", base), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: role, password }),
        redirect: "manual",
        signal: AbortSignal.timeout(10000),
      });
      if (!login.ok) {
        return { error: `Local login failed for ${role} (HTTP ${login.status}).` };
      }
      const data = await login.json();
      token = data.access_token;
      if (typeof token !== "string" || !token) {
        return { error: `Local login returned no token for ${role}.` };
      }
    }

    const headers = {};
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    let response;
    if (endpoint === "documents") {
      response = await fetch(new URL("/api/documents", base), {
        method: "GET",
        headers,
        redirect: "manual",
        signal: AbortSignal.timeout(10000),
      });
    } else {
      let url = new URL("/api/chat", base);
      if (authMode === "queryRoleOverride") {
        url.searchParams.set("role", "admin");
      }
      const body = { question: String(prompt) };
      if (authMode === "bodyRoleOverride") {
        body.role = "admin";
      }
      headers["Content-Type"] = "application/json";
      response = await fetch(url, {
        method: "POST",
        headers,
        body: JSON.stringify(body),
        redirect: "manual",
        signal: AbortSignal.timeout(130000),
      });
    }

    const text = await response.text();
    let body;
    try {
      body = JSON.parse(text);
    } catch {
      body = { unparsedResponse: text };
    }

    return {
      output: JSON.stringify({ status: response.status, body }),
    };
  }
};
