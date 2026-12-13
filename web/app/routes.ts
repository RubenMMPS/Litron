import { type RouteConfig, index, layout, route } from "@react-router/dev/routes";

export default [
  route("login", "routes/login.tsx"),
  layout("routes/shell.tsx", [
    index("routes/new.tsx"),
    route("c/:id", "routes/conversation.tsx"),
    route("memoria", "routes/memory.tsx"),
  ]),
] satisfies RouteConfig;
