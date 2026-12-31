import { expect, test } from "vitest";

import { readApiUrl, readSupabaseConfig } from "./config";

const supabase = {
  SUPABASE_URL: "https://project.example.com",
  SUPABASE_PUBLISHABLE_KEY: "sb_publishable_example",
};

function errorOf(read: () => unknown): string {
  try {
    read();
  } catch (error) {
    return String(error);
  }
  throw new Error("The configuration was accepted");
}

test("reads the configuration of Supabase without the address of the API", () => {
  expect(readSupabaseConfig(supabase)).toEqual({
    supabaseUrl: "https://project.example.com",
    supabasePublishableKey: "sb_publishable_example",
  });
});

test.each(Object.keys(supabase))("names %s when it is missing or empty", (name) => {
  for (const value of [undefined, "  "]) {
    const error = errorOf(() => readSupabaseConfig({ ...supabase, [name]: value }));
    expect(error).toContain(`${name} is missing`);
  }
});

test("names every wrong variable at once", () => {
  const error = errorOf(() => readSupabaseConfig({}));
  for (const name of Object.keys(supabase)) expect(error).toContain(name);
});

const UNSAFE = [
  "http://hidden.example.com",
  "http://127.0.0.1.hidden.example.com",
  "ftp://hidden.example.com",
  "hidden.example.com",
];

test.each([
  ["SUPABASE_URL", undefined],
  ["SUPABASE_URL", "1"],
  ["API_URL", undefined],
])("%s requires HTTPS, with VERCEL=%s", (name, VERCEL) => {
  const read = name === "API_URL" ? readApiUrl : readSupabaseConfig;
  for (const address of UNSAFE) {
    const error = errorOf(() => read({ ...supabase, VERCEL, [name]: address }));
    expect(error).toContain(`${name} must start with https://`);
    expect(error).not.toContain("hidden");
  }
});

test.each(["http://127.0.0.1:8000", "http://localhost:8000"])(
  "accepts %s in the local machine",
  (address) => {
    expect(readApiUrl({ API_URL: address })).toBe(address);
  },
);

test.each([undefined, "1"])(
  "the address of the API is needed when it is read, with VERCEL=%s",
  (VERCEL) => {
    for (const API_URL of [undefined, "  "]) {
      expect(errorOf(() => readApiUrl({ VERCEL, API_URL }))).toContain(
        "API_URL is missing",
      );
    }
    expect(readApiUrl({ VERCEL, API_URL: "https://api.example.com/" })).toBe(
      "https://api.example.com",
    );
  },
);

test("in Vercel the private address can use http, but nothing else", () => {
  expect(readApiUrl({ VERCEL: "1", API_URL: "http://api.internal:3000/" })).toBe(
    "http://api.internal:3000",
  );
  for (const API_URL of ["ftp://hidden.example.com", "hidden.example.com"]) {
    const error = errorOf(() => readApiUrl({ VERCEL: "1", API_URL }));
    expect(error).toContain("API_URL must start with");
    expect(error).not.toContain("hidden");
  }
});

test.each(["sb_secret_hidden", "eyJhbGciOiJIUzI1NiJ9.hidden.hidden"])(
  "rejects a key that is not publishable without showing it",
  (key) => {
    const error = errorOf(() =>
      readSupabaseConfig({ ...supabase, SUPABASE_PUBLISHABLE_KEY: key }),
    );
    expect(error).toContain("SUPABASE_PUBLISHABLE_KEY must be the publishable key");
    expect(error).not.toContain("hidden");
    expect(error).not.toContain(key);
  },
);
