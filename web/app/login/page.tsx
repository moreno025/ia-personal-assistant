import { texts } from "@/lib/texts";

import { LoginForm } from "./login-form";

export default function Login() {
  return (
    <main>
      <h1>{texts.login.title}</h1>
      <LoginForm />
    </main>
  );
}
