import { redirect } from "react-router";
import type { Route } from "./+types/conversation";
import { Chat } from "../components/Chat";
import { ApiError, api } from "../lib/api";

export async function clientLoader({ params }: Route.ClientLoaderArgs) {
  try {
    return await api.session(params.id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) throw redirect("/");
    throw error;
  }
}

export default function Conversation({ loaderData, params }: Route.ComponentProps) {
  return <Chat key={params.id} sessionId={params.id} history={loaderData.history} />;
}
