import { Landscape } from "@/components/landscape";
import { texts } from "@/lib/texts";

import { LoginForm } from "./login-form";
import styles from "./login.module.css";

export default function Login() {
  return (
    <main className={styles.login}>
      <div className={styles.landscape}>
        <Landscape />
      </div>
      <div className={styles.card}>
        <h1>{texts.login.title}</h1>
        <LoginForm />
      </div>
    </main>
  );
}
