import { NavLink, Route, Routes } from "react-router-dom";
import OverviewPage from "./pages/OverviewPage";
import SubscribersPage from "./pages/SubscribersPage";
import UsagePage from "./pages/UsagePage";
import BillingPage from "./pages/BillingPage";

const nav = [
  { to: "/", label: "Обзор", end: true },
  { to: "/subscribers", label: "Абоненты" },
  { to: "/usage", label: "Использование" },
  { to: "/billing", label: "Биллинг" },
];

export default function App() {
  return (
    <div className="shell">
      <div className="signal-grid" aria-hidden="true" />
      <header className="topbar">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>
          <div>
            <p className="brand-name">СеверЛинк</p>
            <p className="brand-sub">Кабинет оператора · учебный контур</p>
          </div>
        </div>
        <nav className="nav">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                isActive ? "nav-link active" : "nav-link"
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="docs-links">
          <a href="http://localhost:5001/api/docs" target="_blank" rel="noreferrer">
            Swagger Subscribers
          </a>
          <a href="http://localhost:5002/api/docs" target="_blank" rel="noreferrer">
            Usage
          </a>
          <a href="http://localhost:5003/api/docs" target="_blank" rel="noreferrer">
            Billing
          </a>
        </div>
      </header>

      <main className="content">
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/subscribers" element={<SubscribersPage />} />
          <Route path="/usage" element={<UsagePage />} />
          <Route path="/billing" element={<BillingPage />} />
        </Routes>
      </main>
    </div>
  );
}
