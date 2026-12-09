import type { FormEvent } from "react";
import { useState } from "react";

import { ApiError, api } from "./api/workspace";
import type { User } from "./api/workspace";
import { ServiceStatus } from "./ServiceStatus";
import { Workspace } from "./workspace/Workspace";
import { ActionError, Loading, useAction, useRead } from "./workspace/shared";

function Login({ onLogin }: { onLogin: (user: User) => void }) {
  const action = useAction();
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    void action.run(async () => {
      const user = await api.login({
        username: String(values.get("username")),
        password: String(values.get("password")),
      });
      form.reset();
      onLogin(user);
    });
  }
  return (
    <section className="panel" aria-labelledby="login-heading">
      <h2 id="login-heading">Вход в систему</h2>
      <form className="fields" onSubmit={submit}>
        <label>
          Имя пользователя
          <input name="username" autoComplete="username" maxLength={150} required />
        </label>
        <label>
          Пароль
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        <ActionError error={action.error} />
        <button className="primary" disabled={action.busy}>
          Войти
        </button>
      </form>
    </section>
  );
}

function Identity() {
  const initial = useRead(api.me);
  const [session, setSession] = useState<{ user: User | null }>();
  const user = session ? session.user : initial.data;
  if (user) {
    return (
      <Workspace
        key={user.id}
        user={user}
        onLogin={(next) => setSession({ user: next })}
        onLogout={() => setSession({ user: null })}
        renderSignIn={(onLogin) => <Login onLogin={onLogin} />}
      />
    );
  }
  const guest =
    session || (initial.error instanceof ApiError && [401, 403].includes(initial.error.status));
  return (
    <>
      <header className="topbar">
        <div className="shell">IT Asset Manager</div>
      </header>
      <main className="shell entry">
        <div>
          <ServiceStatus />
        </div>
        {guest ? (
          <Login onLogin={(next) => setSession({ user: next })} />
        ) : (
          <Loading error={initial.error} reload={initial.reload} />
        )}
      </main>
    </>
  );
}

export function App() {
  if (/^\/status(?:\/|$)/.test(window.location.pathname)) {
    return (
      <>
        <header className="topbar">
          <div className="shell">IT Asset Manager</div>
        </header>
        <main className="shell">
          <ServiceStatus />
          <a className="home-link" href="/">
            Вернуться в приложение
          </a>
        </main>
      </>
    );
  }
  return <Identity />;
}
