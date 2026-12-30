import { expect, test } from "vitest";

import { readConfig } from "./config";

const valid = {
  API_URL: "https://api.example.com",
  SUPABASE_URL: "https://project.example.com",
  SUPABASE_PUBLISHABLE_KEY: "sb_publishable_example",
};

function errorOf(environment: Record<string, string | undefined>): string {
  try {
    readConfig(environment);
  } catch (error) {
    return String(error);
  }
  throw new Error("The configuration was accepted");
}

test("reads a valid configuration", () => {
  expect(readConfig({ ...valid, API_URL: "https://api.example.com/" })).toEqual({
    apiUrl: "https://api.example.com",
    supabaseUrl: "https://project.example.com",
    supabasePublishableKey: "sb_publishable_example",
  });
});

test.each(Object.keys(valid))("names %s when it is missing or empty", (name) => {
  expect(errorOf({ ...valid, [name]: undefined })).toContain(`${name} is missing`);
  expect(errorOf({ ...valid, [name]: "  " })).toContain(`${name} is missing`);
});

test("names every wrong variable at once", () => {
  const error = errorOf({});
  for (const name of Object.keys(valid)) expect(error).toContain(name);
});

test.each(["API_URL", "SUPABASE_URL"])("%s requires HTTPS", (name) => {
  for (const address of [
    "http://hidden.example.com",
    "http://127.0.0.1.hidden.example.com",
    "ftp://hidden.example.com",
    "hidden.example.com",
  ]) {
    const error = errorOf({ ...valid, [name]: address });
    expect(error).toContain(`${name} must start with https://`);
    expect(error).not.toContain("hidden");
  }
});

test.each(["http://127.0.0.1:8000", "http://localhost:8000"])(
  "accepts %s in the local machine",
  (address) => {
    expect(readConfig({ ...valid, API_URL: address }).apiUrl).toBe(address);
  },
);

test.each(["sb_secret_hidden", "eyJhbGciOiJIUzI1NiJ9.hidden.hidden"])(
  "rejects a key that is not publishable without showing it",
  (key) => {
    const error = errorOf({ ...valid, SUPABASE_PUBLISHABLE_KEY: key });
    expect(error).toContain("SUPABASE_PUBLISHABLE_KEY must be the publishable key");
    expect(error).not.toContain("hidden");
    expect(error).not.toContain(key);
  },
);
