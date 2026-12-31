export type SupabaseConfig = {
  supabaseUrl: string;
  supabasePublishableKey: string;
};

type Environment = Record<string, string | undefined>;

type Rule = { isValid: (value: string) => boolean; text: string };

const LOCAL_HOSTS = ["127.0.0.1", "localhost"];

const safeAddress: Rule = {
  isValid: (value) => {
    if (!URL.canParse(value)) return false;
    const { protocol, hostname } = new URL(value);
    return (
      protocol === "https:" ||
      (protocol === "http:" && LOCAL_HOSTS.includes(hostname))
    );
  },
  text: "must start with https://, except in the local machine",
};

// Vercel gives the address of a private connection, which can use http.
const webAddress: Rule = {
  isValid: (value) =>
    URL.canParse(value) &&
    ["https:", "http:"].includes(new URL(value).protocol),
  text: "must start with https:// or http://",
};

const publishableKey: Rule = {
  isValid: (value) => value.startsWith("sb_publishable_"),
  text: "must be the publishable key (sb_publishable_...), never the secret one",
};

/** Fails with the name of every variable that is wrong, never with its value. */
function read<Name extends string>(
  environment: Environment,
  rules: Record<Name, Rule>,
): Record<Name, string> {
  const values = {} as Record<Name, string>;
  const problems: string[] = [];
  for (const name of Object.keys(rules) as Name[]) {
    const value = environment[name]?.trim() ?? "";
    if (!value) problems.push(`${name} is missing`);
    else if (!rules[name].isValid(value)) {
      problems.push(`${name} ${rules[name].text}`);
    }
    values[name] = value;
  }
  if (problems.length > 0) {
    throw new Error(`The configuration is not valid: ${problems.join("; ")}`);
  }
  return values;
}

export function isInVercel(environment: Environment = process.env): boolean {
  return environment.VERCEL === "1";
}

export function readSupabaseConfig(
  environment: Environment = process.env,
): SupabaseConfig {
  const values = read(environment, {
    SUPABASE_URL: safeAddress,
    SUPABASE_PUBLISHABLE_KEY: publishableKey,
  });
  return {
    supabaseUrl: values.SUPABASE_URL,
    supabasePublishableKey: values.SUPABASE_PUBLISHABLE_KEY,
  };
}

/** In Vercel it only exists while a function runs: not in the build or in `proxy.ts`. */
export function readApiUrl(environment: Environment = process.env): string {
  const { API_URL } = read(environment, {
    API_URL: isInVercel(environment) ? webAddress : safeAddress,
  });
  return API_URL.replace(/\/+$/, "");
}
