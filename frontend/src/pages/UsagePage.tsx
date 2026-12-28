import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api/client";
import type { Subscriber, UsageRecord } from "../api/types";

export default function UsagePage() {
  const [subscribers, setSubscribers] = useState<Subscriber[]>([]);
  const [selectedId, setSelectedId] = useState<number | "">("");
  const [records, setRecords] = useState<UsageRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [form, setForm] = useState({
    service_type: "voice" as "voice" | "data",
    quantity: 61,
  });

  useEffect(() => {
    api
      .listSubscribers()
      .then((data) => {
        setSubscribers(data);
        const firstActive = data.find((s) => s.status === "active");
        if (firstActive) setSelectedId(firstActive.id);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Ошибка загрузки")
      );
  }, []);

  useEffect(() => {
    if (selectedId === "") return;
    api
      .listUsage(selectedId)
      .then(setRecords)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Ошибка истории")
      );
  }, [selectedId]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (selectedId === "") return;
    setError(null);
    setMessage(null);
    const service_type = form.service_type;
    const unit = service_type === "voice" ? "SECOND" : "MEGABYTE";
    try {
      const result = await api.createUsage({
        usage_id: crypto.randomUUID(),
        subscriber_id: selectedId,
        service_type,
        quantity: Number(form.quantity),
        unit,
        occurred_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
      });
      setMessage(
        result.status === "rated"
          ? `Запись ${result.usage_id.slice(0, 8)}… тарифицирована`
          : `Запись сохранена со статусом ${result.status}`
      );
      const refreshed = await api.listUsage(selectedId);
      setRecords(refreshed);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось отправить");
    }
  }

  return (
    <section className="page">
      <header className="page-head">
        <h1>Использование</h1>
        <p>
          Voice считается в секундах (округление вверх до минут в Billing), data —
          в мегабайтах.
        </p>
      </header>

      {error && <p className="error-banner">{error}</p>}
      {message && <p className="ok-banner">{message}</p>}

      <div className="split">
        <form className="panel-form stacked" onSubmit={onSubmit}>
          <label>
            Абонент
            <select
              value={selectedId}
              onChange={(e) =>
                setSelectedId(e.target.value ? Number(e.target.value) : "")
              }
              required
            >
              <option value="">Выберите</option>
              {subscribers.map((s) => (
                <option key={s.id} value={s.id}>
                  #{s.id} {s.subscriber_number} ({s.status})
                </option>
              ))}
            </select>
          </label>
          <label>
            Услуга
            <select
              value={form.service_type}
              onChange={(e) =>
                setForm((f) => ({
                  ...f,
                  service_type: e.target.value as "voice" | "data",
                }))
              }
            >
              <option value="voice">voice / SECOND</option>
              <option value="data">data / MEGABYTE</option>
            </select>
          </label>
          <label>
            Количество
            <input
              type="number"
              min={1}
              value={form.quantity}
              onChange={(e) =>
                setForm((f) => ({ ...f, quantity: Number(e.target.value) }))
              }
              required
            />
          </label>
          <button className="btn primary" type="submit">
            Отправить запись
          </button>
        </form>

        <div className="table-wrap grow">
          <table>
            <thead>
              <tr>
                <th>usage_id</th>
                <th>Тип</th>
                <th>Кол-во</th>
                <th>Время</th>
                <th>Статус</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.usage_id}>
                  <td className="mono">{r.usage_id.slice(0, 8)}…</td>
                  <td>{r.service_type}</td>
                  <td className="mono">
                    {r.quantity} {r.unit}
                  </td>
                  <td className="mono">{r.occurred_at}</td>
                  <td>
                    <span className={`status status-${r.status}`}>{r.status}</span>
                  </td>
                </tr>
              ))}
              {records.length === 0 && (
                <tr>
                  <td colSpan={5} className="muted">
                    Нет записей для выбранного абонента
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
