"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { callApi } from "@/lib/server/api";
import * as session from "@/lib/server/session";

export type LoginState = {
  error: "wrong" | "unavailable" | "forbidden" | null;
  email: string;
};

async function sessionCookies(): Promise<session.SessionCookies> {
  const store = await cookies();
  return {
    getAll: () => store.getAll(),
    setAll: (changes) => {
      for (const { name, value, options } of changes) {
        store.set(name, value, options);
      }
    },
  };
}

function field(form: FormData, name: string): string {
  const value = form.get(name);
  return typeof value === "string" ? value : "";
}

export async function signIn(
  _previous: LoginState,
  form: FormData,
): Promise<LoginState> {
  const email = field(form, "email").trim();
  const password = field(form, "password");
  if (!email || !password) return { error: "wrong", email };

  const store = await sessionCookies();
  const result = await session.signIn(store, email, password);
  if (result.status !== "active") return { error: result.status, email };

  // Only the API knows which account is allowed.
  const response = await callApi("/messages", result.accessToken);
  await response?.body?.cancel();
  if (response?.status === 401 || response?.status === 403) {
    await session.signOut(store);
    return {
      error: response.status === 403 ? "forbidden" : "unavailable",
      email,
    };
  }
  redirect("/");
}

export async function signOut(): Promise<void> {
  await session.signOut(await sessionCookies());
  redirect("/login");
}
