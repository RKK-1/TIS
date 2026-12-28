from flask import Flask, jsonify, render_template_string

OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {
        "title": "СеверЛинк Billing API",
        "description": "Тарифы, тарификация и начисления.",
        "version": "1.0.0",
    },
    "servers": [{"url": "/"}],
    "tags": [
        {"name": "system"},
        {"name": "tariffs"},
        {"name": "internal"},
        {"name": "charges"},
    ],
    "paths": {
        "/health": {
            "get": {
                "tags": ["system"],
                "summary": "Health check",
                "operationId": "health",
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {"status": {"type": "string"}},
                                },
                                "example": {"status": "ok"},
                            }
                        },
                    }
                },
            }
        },
        "/api/v1/tariffs": {
            "get": {
                "tags": ["tariffs"],
                "summary": "Список тарифов",
                "operationId": "listTariffs",
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "array",
                                    "items": {"$ref": "#/components/schemas/Tariff"},
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "tags": ["tariffs"],
                "summary": "Создание тарифа",
                "operationId": "createTariff",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/TariffCreate"},
                            "example": {
                                "code": "BASIC",
                                "voice_price_per_minute_minor": 100,
                                "data_price_per_mb_minor": 10,
                                "currency": "RUB",
                            },
                        }
                    },
                },
                "responses": {
                    "201": {
                        "description": "Created",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Tariff"}
                            }
                        },
                    },
                    "400": {
                        "description": "Invalid payload",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                    "409": {
                        "description": "Duplicate tariff",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                },
            },
        },
        "/api/v1/tariffs/{tariff_code}": {
            "get": {
                "tags": ["tariffs"],
                "summary": "Тариф по коду",
                "operationId": "getTariff",
                "parameters": [
                    {
                        "name": "tariff_code",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string", "example": "BASIC"},
                    }
                ],
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Tariff"}
                            }
                        },
                    },
                    "404": {
                        "description": "Not found",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                },
            }
        },
        "/internal/v1/rating-events": {
            "post": {
                "tags": ["internal"],
                "summary": "Событие тарификации",
                "operationId": "createRatingEvent",
                "parameters": [
                    {
                        "name": "X-Correlation-ID",
                        "in": "header",
                        "required": False,
                        "schema": {"type": "string"},
                        "example": "req-demo-001",
                    }
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/RatingEvent"},
                            "example": {
                                "event_id": "e4d59a68-eaaf-4f0f-a50c-f6e647c32756",
                                "event_type": "UsageRecorded",
                                "usage_id": "6ea07812-e904-4a1e-a3a0-c735cb0ec6db",
                                "subscriber_id": 1,
                                "tariff_code": "BASIC",
                                "service_type": "voice",
                                "quantity": 61,
                                "unit": "SECOND",
                                "occurred_at": "2026-11-15T10:30:00Z",
                            },
                        }
                    },
                },
                "responses": {
                    "201": {
                        "description": "Начисление создано",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Charge"}
                            }
                        },
                    },
                    "200": {
                        "description": "Идемпотентный повтор",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Charge"}
                            }
                        },
                    },
                    "400": {
                        "description": "Invalid payload",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                    "422": {
                        "description": "Unknown tariff",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                },
            }
        },
        "/api/v1/subscribers/{subscriber_id}/charges": {
            "get": {
                "tags": ["charges"],
                "summary": "Начисления абонента",
                "operationId": "listCharges",
                "parameters": [
                    {
                        "name": "subscriber_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "integer", "example": 1},
                    },
                    {
                        "name": "limit",
                        "in": "query",
                        "required": False,
                        "schema": {"type": "integer", "default": 100, "maximum": 200},
                    },
                ],
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "array",
                                    "items": {"$ref": "#/components/schemas/Charge"},
                                }
                            }
                        },
                    }
                },
            }
        },
        "/api/v1/subscribers/{subscriber_id}/billing-summary": {
            "get": {
                "tags": ["charges"],
                "summary": "Сводка по абоненту",
                "operationId": "billingSummary",
                "parameters": [
                    {
                        "name": "subscriber_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "integer", "example": 1},
                    }
                ],
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "$ref": "#/components/schemas/BillingSummary"
                                }
                            }
                        },
                    }
                },
            }
        },
    },
    "components": {
        "schemas": {
            "Tariff": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "example": "BASIC"},
                    "voice_price_per_minute_minor": {
                        "type": "integer",
                        "example": 100,
                    },
                    "data_price_per_mb_minor": {"type": "integer", "example": 10},
                    "currency": {"type": "string", "example": "RUB"},
                },
            },
            "TariffCreate": {
                "type": "object",
                "required": [
                    "code",
                    "voice_price_per_minute_minor",
                    "data_price_per_mb_minor",
                ],
                "properties": {
                    "code": {"type": "string", "example": "BASIC"},
                    "voice_price_per_minute_minor": {
                        "type": "integer",
                        "minimum": 0,
                        "example": 100,
                    },
                    "data_price_per_mb_minor": {
                        "type": "integer",
                        "minimum": 0,
                        "example": 10,
                    },
                    "currency": {"type": "string", "example": "RUB", "default": "RUB"},
                },
            },
            "RatingEvent": {
                "type": "object",
                "required": [
                    "event_id",
                    "event_type",
                    "usage_id",
                    "subscriber_id",
                    "tariff_code",
                    "service_type",
                    "quantity",
                    "unit",
                    "occurred_at",
                ],
                "properties": {
                    "event_id": {
                        "type": "string",
                        "format": "uuid",
                        "example": "e4d59a68-eaaf-4f0f-a50c-f6e647c32756",
                    },
                    "event_type": {
                        "type": "string",
                        "enum": ["UsageRecorded"],
                        "example": "UsageRecorded",
                    },
                    "usage_id": {
                        "type": "string",
                        "format": "uuid",
                        "example": "6ea07812-e904-4a1e-a3a0-c735cb0ec6db",
                    },
                    "subscriber_id": {"type": "integer", "example": 1, "minimum": 1},
                    "tariff_code": {"type": "string", "example": "BASIC"},
                    "service_type": {
                        "type": "string",
                        "enum": ["voice", "data"],
                        "example": "voice",
                    },
                    "quantity": {"type": "integer", "minimum": 1, "example": 61},
                    "unit": {
                        "type": "string",
                        "enum": ["SECOND", "MEGABYTE"],
                        "example": "SECOND",
                    },
                    "occurred_at": {
                        "type": "string",
                        "format": "date-time",
                        "example": "2026-11-15T10:30:00Z",
                    },
                },
            },
            "Charge": {
                "type": "object",
                "properties": {
                    "charge_id": {"type": "integer", "example": 1},
                    "usage_id": {"type": "string", "format": "uuid"},
                    "subscriber_id": {"type": "integer", "example": 1},
                    "service_type": {"type": "string", "enum": ["voice", "data"]},
                    "billed_units": {"type": "integer", "example": 2},
                    "amount_minor": {"type": "integer", "example": 200},
                    "currency": {"type": "string", "example": "RUB"},
                },
            },
            "BillingSummary": {
                "type": "object",
                "properties": {
                    "subscriber_id": {"type": "integer", "example": 1},
                    "charges_count": {"type": "integer", "example": 2},
                    "total_amount_minor": {"type": "integer", "example": 450},
                    "currency": {"type": "string", "example": "RUB"},
                    "by_service_minor": {
                        "type": "object",
                        "properties": {
                            "voice": {"type": "integer", "example": 200},
                            "data": {"type": "integer", "example": 250},
                        },
                    },
                },
            },
            "Error": {
                "type": "object",
                "properties": {
                    "error": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string"},
                            "message": {"type": "string"},
                        },
                    }
                },
            },
        }
    },
}

SWAGGER_HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <title>{{ title }}</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui.css" />
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui-bundle.js"></script>
  <script>
    window.ui = SwaggerUIBundle({
      url: '/openapi.json',
      dom_id: '#swagger-ui',
      tryItOutEnabled: true,
      displayRequestDuration: true,
      defaultModelsExpandDepth: 2,
      defaultModelExpandDepth: 2,
      requestInterceptor: (req) => {
        if (req.body && !req.headers['Content-Type'] && !req.headers['content-type']) {
          req.headers['Content-Type'] = 'application/json';
        }
        return req;
      }
    });
  </script>
</body>
</html>
"""


def init_swagger(app: Flask) -> None:
    @app.get("/openapi.json")
    def openapi_json():
        return jsonify(OPENAPI_SPEC)

    @app.get("/api/docs")
    def api_docs():
        return render_template_string(
            SWAGGER_HTML, title=OPENAPI_SPEC["info"]["title"]
        )
