import "server-only";

/** Identifier of the published version, which is not a secret. */
export function currentVersion(): string {
  return process.env.VERCEL_DEPLOYMENT_ID ?? "local";
}
