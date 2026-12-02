import { useEffect, useState } from "react";

import { getReadiness } from "./api/health";

type Status = "loading" | "ready" | "unavailable" | "error";

const messages: Record<Status, { title: string; detail: string }> = {
  loading: {
    title: "Проверка подключения",
    detail: "Ожидаем ответ сервиса.",
  },
  ready: {
    title: "Сервис готов к работе",
    detail: "Подключение к базе данных установлено.",
  },
  unavailable: {
    title: "База данных недоступна",
    detail: "Сервис ответил, но не смог подключиться к базе данных.",
  },
  error: {
    title: "Не удалось проверить состояние",
    detail: "Не получен ожидаемый ответ сервиса.",
  },
};

export function App() {
  const [attempt, setAttempt] = useState(0);
  const [status, setStatus] = useState<Status>("loading");

  useEffect(() => {
    const request = new AbortController();
    void getReadiness(request.signal).then(
      (result) => {
        if (!request.signal.aborted) setStatus(result);
      },
      () => {
        if (!request.signal.aborted) setStatus("error");
      },
    );
    return () => request.abort();
  }, [attempt]);

  function retry() {
    setStatus("loading");
    setAttempt((previous) => previous + 1);
  }

  return (
    <>
      <header className="topbar">
        <div className="shell">IT Asset Manager</div>
      </header>
      <main className="shell">
        <h1>Состояние сервиса</h1>
        <section className="status-panel" aria-label="Доступность приложения">
          <div className="status-message" role="status" data-state={status}>
            <span className="status-indicator" aria-hidden="true" />
            <div>
              <h2>{messages[status].title}</h2>
              <p>{messages[status].detail}</p>
            </div>
          </div>
          <button type="button" onClick={retry} disabled={status === "loading"}>
            Проверить снова
          </button>
        </section>
      </main>
    </>
  );
}
