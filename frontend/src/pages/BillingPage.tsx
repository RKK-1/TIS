import { useEffect, useState } from "react";
import { api, formatMinor } from "../api/client";
import type {
  BillingSummary,
  Charge,
  Subscriber,
  Tariff,
} from "../api/types";

export default function BillingPage() {
  const [tariffs, setTariffs] = useState<Tariff[]>([]);
  const [subscribers, setSubscribers] = useState<Subscriber[]>([]);
  const [selectedId, setSelectedId] = useState<number | "">("");
  const [charges, setCharges] = useState<Charge[]>([]);
  const [summary, setSummary] = useState<BillingSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.listTariffs(), api.listSubscribers()])
      .then(([t, s]) => {
        setTariffs(t);
        setSubscribers(s);
        const first = s[0];
        if (first) setSelectedId(first.id);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Ошибка загрузки")
      );
  }, []);

  useEffect(() => {
    if (selectedId === "") return;
    Promise.all([
      api.listCharges(selectedId),
      api.billingSummary(selectedId),
    ])
      .then(([c, s]) => {
        setCharges(c);
        setSummary(s);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Ошибка биллинга")
      );
  }, [selectedId]);

  return (
    <section className="page">
      <header className="page-head">
        <h1>Биллинг</h1>
        <p>
          Цены в минорных единицах (копейки). Голос: ceil(сек/60) × цена минуты.
          Данные: МБ × цена МБ.
        </p>
      </header>

      {error && <p className="error-banner">{error}</p>}

      <div className="tariff-strip">
        {tariffs.map((t) => (
          <div key={t.code} className="tariff-item">
            <span className="mono">{t.code}</span>
            <span>
              голос {t.voice_price_per_minute_minor} / мин · данные{" "}
              {t.data_price_per_mb_minor} / МБ
            </span>
          </div>
        ))}
        {tariffs.length === 0 && (
          <p className="muted">Тарифы появятся после seed</p>
        )}
      </div>

      <label className="inline-select">
        Абонент
        <select
          value={selectedId}
          onChange={(e) =>
            setSelectedId(e.target.value ? Number(e.target.value) : "")
          }
        >
          <option value="">Выберите</option>
          {subscribers.map((s) => (
            <option key={s.id} value={s.id}>
              #{s.id} {s.subscriber_number} · {s.tariff_code}
            </option>
          ))}
        </select>
      </label>

      {summary && (
        <div className="metrics compact">
          <div className="metric">
            <span className="metric-label">Всего</span>
            <span className="metric-value mono">
              {formatMinor(summary.total_amount_minor, summary.currency)}
            </span>
          </div>
          <div className="metric">
            <span className="metric-label">Начислений</span>
            <span className="metric-value mono">{summary.charges_count}</span>
          </div>
          <div className="metric">
            <span className="metric-label">Голос / данные</span>
            <span className="metric-value mono">
              {formatMinor(summary.by_service_minor.voice)} /{" "}
              {formatMinor(summary.by_service_minor.data)}
            </span>
          </div>
        </div>
      )}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>charge_id</th>
              <th>usage_id</th>
              <th>Услуга</th>
              <th>Единицы</th>
              <th>Сумма</th>
            </tr>
          </thead>
          <tbody>
            {charges.map((c) => (
              <tr key={c.charge_id}>
                <td className="mono">{c.charge_id}</td>
                <td className="mono">{c.usage_id.slice(0, 8)}…</td>
                <td>{c.service_type}</td>
                <td className="mono">{c.billed_units}</td>
                <td className="mono">
                  {formatMinor(c.amount_minor, c.currency)}
                </td>
              </tr>
            ))}
            {charges.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  Начислений пока нет
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
