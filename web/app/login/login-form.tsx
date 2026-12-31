"use client";

import { useActionState } from "react";

import { useTexts } from "@/components/texts";

import { type LoginState, signIn } from "./actions";

const EMPTY: LoginState = { error: null, email: "" };

export function LoginForm() {
  const texts = useTexts();
  const [state, action, pending] = useActionState(signIn, EMPTY);

  return (
    <form action={action}>
      <p>
        <label htmlFor="email">{texts.login.email}</label>
        <input
          id="email"
          name="email"
          type="email"
          autoComplete="username"
          defaultValue={state.email}
          required
        />
      </p>
      <p>
        <label htmlFor="password">{texts.login.password}</label>
        <input
          id="password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
        />
      </p>
      <p role="alert">{state.error && texts.login.errors[state.error]}</p>
      <button type="submit" disabled={pending}>
        {pending ? texts.login.submitting : texts.login.submit}
      </button>
    </form>
  );
}
