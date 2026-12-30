export type Config = {
  apiUrl: string;
  supabaseUrl: string;
  supabasePublishableKey: string;
};

type Environment = Record<string, string | undefined>;

const LOCAL_HOSTS = ["127.0.0.1", "localhost"];

function isSafeAddress(value: string): boolean {
  if (!URL.canParse(value)) return false;
  const { protocol, hostname } = new URL(value);
  return (
    protocol === "https:" ||
    (protocol === "http:" && LOCAL_HOSTS.includes(hostname))
  );
}

/** Fails with the name of every variable that is wrong, never with its value. */
export function readConfig(environment: Environment = process.env): Config {
  const problems: string[] = [];

  function read(
    name: string,
    isValid: (value: string) => boolean,
    rule: string,
  ): string {
    const value = environment[name]?.trim() ?? "";
    if (!value) problems.push(`${name} is missing`);
    else if (!isValid(value)) problems.push(`${name} ${rule}`);
    return value;
  }

  const addressRule = "must start with https://, except in the local machine";
  const config = {
    apiUrl: read("API_URL", isSafeAddress, addressRule).replace(/\/+$/, ""),
    supabaseUrl: read("SUPABASE_URL", isSafeAddress, addressRule),
    supabasePublishableKey: read(
      "SUPABASE_PUBLISHABLE_KEY",
      (value) => value.startsWith("sb_publishable_"),
      "must be the publishable key (sb_publishable_...), never the secret one",
    ),
  };

  if (problems.length > 0) {
    throw new Error(`The configuration is not valid: ${problems.join("; ")}`);
  }
  return config;
}
