import { Landscape } from "@/components/landscape";
import { currentLanguage } from "@/lib/server/language";
import { textsFor } from "@/lib/texts";

import { LoginForm } from "./login-form";
import styles from "./login.module.css";

export default async function Login() {
  const texts = textsFor(await currentLanguage());

  return (
    <main className={styles.login}>
      <div className={styles.landscape}>
        <Landscape label={texts.landscape} />
      </div>
      <div className={styles.card}>
        <h1>{texts.login.title}</h1>
        <LoginForm />
      </div>
    </main>
  );
}
