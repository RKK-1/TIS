export type SubscriberStatus = "active" | "suspended" | "closed";

export interface Subscriber {
  id: number;
  subscriber_id: number;
  subscriber_number: string;
  subscriber_reference: string;
  tariff_code: string;
  status: SubscriberStatus;
}

export interface UsageRecord {
  usage_id: string;
  subscriber_id: number;
  service_type: "voice" | "data";
  quantity: number;
  unit: "SECOND" | "MEGABYTE";
  occurred_at: string;
  status: "rating_pending" | "rated" | "rejected";
  tariff_code?: string | null;
  correlation_id?: string | null;
  error?: { code: string; message: string };
  charge?: Charge;
}

export interface Tariff {
  code: string;
  voice_price_per_minute_minor: number;
  data_price_per_mb_minor: number;
  currency: string;
}

export interface Charge {
  charge_id: number;
  usage_id: string;
  subscriber_id: number;
  service_type: "voice" | "data";
  billed_units: number;
  amount_minor: number;
  currency: string;
}

export interface BillingSummary {
  subscriber_id: number;
  charges_count: number;
  total_amount_minor: number;
  currency: string;
  by_service_minor: {
    voice: number;
    data: number;
  };
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
  };
}
