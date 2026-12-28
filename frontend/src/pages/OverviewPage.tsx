import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, formatMinor } from "../api/client";
import type { BillingSummary, Subscriber, Tariff } from "../api/types";

export default function OverviewPage() {
  const [subscribers, setSubscribers] = useState<Subscriber[]>([]);
  const [tariffs, setTariffs] = useState<Tariff[]>([]);
  const [summaries, setSummaries] = useState<BillingSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [subs, tarr] = await Promise.all([
          api.listSubscribers(),
          api.listTariffs(),
        ]);
        const active = subs.filter((s) => s.status === "active").slice(0, 5);
        const sums = await Promise.all(
          active.map((s) => api.billingSummary(s.id).catch(() => null))
        );
        if (!cancelled) {
          setSubscribers(subs);
          setTariffs(tarr);
          setSummaries(sums.filter(Boolean) as BillingSummary[]);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Ошибка загрузки");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const totalMinor = summaries.reduce((acc, s) => acc + s.total_amount_minor, 0);
  const activeCount = subscribers.filter((s) => s.status === "active").length;

  return (
    <section className="page">
      <div className="page-hero">
        <p className="eyebrow">Операторский контур</p>
        <h1>СеверЛинк</h1>
        <p className="lede">
          Учёт абонентов, фактов использования и детерминированной тарификации
          в учебном микросервисном контуре.
        </p>
        <div className="cta-row">
          <Link className="btn primary" to="/subscribers">
            К абонентам
          </Link>
          <Link className="btn ghost" to="/usage">
            Записать usage
          </Link>
        </div>
      </div>

      {loading && <p className="muted">Загрузка сводки…</p>}
      {error && <p className="error-banner">{error}</p>}

      {!loading && !error && (
        <div className="metrics">
          <div className="metric">
            <span className="metric-label">Абоненты</span>
            <span className="metric-value mono">{subscribers.length}</span>
            <span className="metric-hint">{activeCount} активных</span>
          </div>
          <div className="metric">
            <span className="metric-label">Тарифы</span>
            <span className="metric-value mono">{tariffs.length}</span>
            <span className="metric-hint">
              {tariffs.map((t) => t.code).join(" · ") || "—"}
            </span>
          </div>
          <div className="metric">
            <span className="metric-label">Начислено</span>
            <span className="metric-value mono">{formatMinor(totalMinor)}</span>
            <span className="metric-hint">по выборке активных</span>
          </div>
        </div>
      )}
    </section>
  );
}
