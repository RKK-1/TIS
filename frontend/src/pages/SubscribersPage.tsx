import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api/client";
import type { Subscriber, SubscriberStatus } from "../api/types";

const emptyForm = {
  subscriber_number: "+70000000006",
  subscriber_reference: "severlink-new-001",
  tariff_code: "BASIC",
};

export default function SubscribersPage() {
  const [items, setItems] = useState<Subscriber[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    const data = await api.listSubscribers();
    setItems(data);
  }

  useEffect(() => {
    load().catch((err) =>
      setError(err instanceof Error ? err.message : "Ошибка загрузки")
    );
  }, []);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.createSubscriber(form);
      setForm({
        ...emptyForm,
        subscriber_number: `+700000000${String(Math.floor(Math.random() * 90 + 10))}`,
        subscriber_reference: `severlink-new-${Date.now().toString().slice(-4)}`,
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось создать");
    } finally {
      setBusy(false);
    }
  }

  async function setStatus(id: number, status: SubscriberStatus) {
    setError(null);
    try {
      await api.updateStatus(id, status);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось сменить статус");
    }
  }

  return (
    <section className="page">
      <header className="page-head">
        <h1>Абоненты</h1>
        <p>Регистрация абонента, тарифный план и статусы: active, suspended, closed.</p>
      </header>

      {error && <p className="error-banner">{error}</p>}

      <form className="panel-form" onSubmit={onCreate}>
        <label>
          Номер
          <input
            value={form.subscriber_number}
            onChange={(e) =>
              setForm((f) => ({ ...f, subscriber_number: e.target.value }))
            }
            required
          />
        </label>
        <label>
          Reference
          <input
            value={form.subscriber_reference}
            onChange={(e) =>
              setForm((f) => ({ ...f, subscriber_reference: e.target.value }))
            }
            required
          />
        </label>
        <label>
          Тариф
          <input
            value={form.tariff_code}
            onChange={(e) =>
              setForm((f) => ({ ...f, tariff_code: e.target.value.toUpperCase() }))
            }
            required
          />
        </label>
        <button className="btn primary" type="submit" disabled={busy}>
          Зарегистрировать
        </button>
      </form>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Номер</th>
              <th>Reference</th>
              <th>Тариф</th>
              <th>Статус</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td className="mono">{item.id}</td>
                <td className="mono">{item.subscriber_number}</td>
                <td>{item.subscriber_reference}</td>
                <td className="mono">{item.tariff_code}</td>
                <td>
                  <span className={`status status-${item.status}`}>
                    {item.status}
                  </span>
                </td>
                <td className="actions">
                  {item.status !== "active" && (
                    <button
                      type="button"
                      className="btn tiny"
                      onClick={() => setStatus(item.id, "active")}
                    >
                      Разблок.
                    </button>
                  )}
                  {item.status === "active" && (
                    <button
                      type="button"
                      className="btn tiny"
                      onClick={() => setStatus(item.id, "suspended")}
                    >
                      Блок.
                    </button>
                  )}
                  {item.status !== "closed" && (
                    <button
                      type="button"
                      className="btn tiny danger"
                      onClick={() => setStatus(item.id, "closed")}
                    >
                      Закрыть
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
