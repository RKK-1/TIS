import type {
  ApiErrorBody,
  BillingSummary,
  Charge,
  Subscriber,
  SubscriberStatus,
  Tariff,
  UsageRecord,
} from "./types";

const SUB = "/api/subscribers";
const USE = "/api/usage";
const BILL = "/api/billing";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error(
        response.ok
          ? "Сервер вернул не-JSON ответ"
          : `Ошибка HTTP ${response.status} (прокси/шлюз недоступен)`
      );
    }
  }

  if (!response.ok) {
    const err = data as ApiErrorBody | null;
    const message = err?.error?.message || `Ошибка HTTP ${response.status}`;
    throw new Error(message);
  }

  return data as T;
}

export const api = {
  listSubscribers: () => request<Subscriber[]>(`${SUB}/api/v1/subscribers`),
  createSubscriber: (body: {
    subscriber_number: string;
    subscriber_reference: string;
    tariff_code: string;
    status?: SubscriberStatus;
  }) =>
    request<Subscriber>(`${SUB}/api/v1/subscribers`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateStatus: (id: number, status: SubscriberStatus) =>
    request<Subscriber>(`${SUB}/api/v1/subscribers/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  listUsage: (subscriberId: number) =>
    request<UsageRecord[]>(
      `${USE}/api/v1/subscribers/${subscriberId}/usage-records`
    ),
  createUsage: (body: {
    usage_id: string;
    subscriber_id: number;
    service_type: "voice" | "data";
    quantity: number;
    unit: "SECOND" | "MEGABYTE";
    occurred_at: string;
  }) =>
    request<UsageRecord>(`${USE}/api/v1/usage-records`, {
      method: "POST",
      headers: {
        "X-Correlation-ID": `ui-${crypto.randomUUID()}`,
      },
      body: JSON.stringify(body),
    }),

  listTariffs: () => request<Tariff[]>(`${BILL}/api/v1/tariffs`),
  listCharges: (subscriberId: number) =>
    request<Charge[]>(`${BILL}/api/v1/subscribers/${subscriberId}/charges`),
  billingSummary: (subscriberId: number) =>
    request<BillingSummary>(
      `${BILL}/api/v1/subscribers/${subscriberId}/billing-summary`
    ),
};

export function formatMinor(amount: number, currency = "RUB"): string {
  const major = (amount / 100).toFixed(2);
  return `${major} ${currency}`;
}
