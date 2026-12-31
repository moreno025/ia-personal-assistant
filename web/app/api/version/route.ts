import { currentVersion } from "@/lib/server/version";

export const dynamic = "force-dynamic";

/** Without a session: it is not data of the user. */
export function GET(): Response {
  return Response.json(
    { version: currentVersion() },
    { headers: { "Cache-Control": "no-store" } },
  );
}
