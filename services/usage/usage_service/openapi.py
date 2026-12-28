from flask import Flask, jsonify, render_template_string

OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {
        "title": "СеверЛинк Usage API",
        "description": "Приём и хранение записей об использовании услуг.",
        "version": "1.0.0",
    },
    "servers": [{"url": "/"}],
    "tags": [
        {"name": "system"},
        {"name": "usage"},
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
        "/api/v1/usage-records": {
            "post": {
                "tags": ["usage"],
                "summary": "Приём usage-записи",
                "operationId": "createUsageRecord",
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
                            "schema": {"$ref": "#/components/schemas/UsageCreate"},
                            "example": {
                                "usage_id": "6ea07812-e904-4a1e-a3a0-c735cb0ec6db",
                                "subscriber_id": 1,
                                "service_type": "voice",
                                "quantity": 61,
                                "unit": "SECOND",
                                "occurred_at": "2026-11-15T10:30:00Z",
                            },
                            "examples": {
                                "voice": {
                                    "summary": "Голосовой вызов (61 сек → 2 мин)",
                                    "value": {
                                        "usage_id": "6ea07812-e904-4a1e-a3a0-c735cb0ec6db",
                                        "subscriber_id": 1,
                                        "service_type": "voice",
                                        "quantity": 61,
                                        "unit": "SECOND",
                                        "occurred_at": "2026-11-15T10:30:00Z",
                                    },
                                },
                                "data": {
                                    "summary": "Передача данных",
                                    "value": {
                                        "usage_id": "cf84f6ad-80cb-4d1b-a275-2fd1f7384fc9",
                                        "subscriber_id": 1,
                                        "service_type": "data",
                                        "quantity": 125,
                                        "unit": "MEGABYTE",
                                        "occurred_at": "2026-11-15T11:00:00Z",
                                    },
                                },
                            },
                        }
                    },
                },
                "responses": {
                    "201": {
                        "description": "Создана и тарифицирована (rated)",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UsageRecord"}
                            }
                        },
                    },
                    "202": {
                        "description": "Сохранена, тарификация отложена (rating_pending)",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UsageRecord"}
                            }
                        },
                    },
                    "200": {
                        "description": "Идемпотентный повтор того же usage_id",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UsageRecord"}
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
                    "404": {
                        "description": "Subscriber not found",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                    "409": {
                        "description": "Subscriber not active",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                    "503": {
                        "description": "Subscribers unavailable",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                },
            }
        },
        "/api/v1/usage-records/{usage_id}": {
            "get": {
                "tags": ["usage"],
                "summary": "Запись по usage_id",
                "operationId": "getUsageRecord",
                "parameters": [
                    {
                        "name": "usage_id",
                        "in": "path",
                        "required": True,
                        "schema": {
                            "type": "string",
                            "format": "uuid",
                            "example": "6ea07812-e904-4a1e-a3a0-c735cb0ec6db",
                        },
                    }
                ],
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UsageRecord"}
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
        "/api/v1/subscribers/{subscriber_id}/usage-records": {
            "get": {
                "tags": ["usage"],
                "summary": "История абонента",
                "operationId": "listSubscriberUsage",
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
                                    "items": {"$ref": "#/components/schemas/UsageRecord"},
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
            "UsageCreate": {
                "type": "object",
                "required": [
                    "usage_id",
                    "subscriber_id",
                    "service_type",
                    "quantity",
                    "unit",
                    "occurred_at",
                ],
                "properties": {
                    "usage_id": {
                        "type": "string",
                        "format": "uuid",
                        "example": "6ea07812-e904-4a1e-a3a0-c735cb0ec6db",
                    },
                    "subscriber_id": {
                        "type": "integer",
                        "example": 1,
                        "minimum": 1,
                    },
                    "service_type": {
                        "type": "string",
                        "enum": ["voice", "data"],
                        "example": "voice",
                    },
                    "quantity": {
                        "type": "integer",
                        "minimum": 1,
                        "example": 61,
                    },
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
            "UsageRecord": {
                "type": "object",
                "properties": {
                    "usage_id": {"type": "string", "format": "uuid"},
                    "subscriber_id": {"type": "integer", "example": 1},
                    "service_type": {"type": "string", "enum": ["voice", "data"]},
                    "quantity": {"type": "integer"},
                    "unit": {"type": "string", "enum": ["SECOND", "MEGABYTE"]},
                    "occurred_at": {"type": "string", "format": "date-time"},
                    "status": {
                        "type": "string",
                        "enum": ["rating_pending", "rated", "rejected"],
                    },
                    "tariff_code": {"type": "string", "nullable": True},
                    "correlation_id": {"type": "string", "nullable": True},
                    "charge": {"$ref": "#/components/schemas/ChargeBrief"},
                    "error": {"$ref": "#/components/schemas/ErrorBody"},
                },
            },
            "ChargeBrief": {
                "type": "object",
                "properties": {
                    "charge_id": {"type": "integer"},
                    "usage_id": {"type": "string"},
                    "subscriber_id": {"type": "integer"},
                    "service_type": {"type": "string"},
                    "billed_units": {"type": "integer"},
                    "amount_minor": {"type": "integer"},
                    "currency": {"type": "string"},
                },
            },
            "ErrorBody": {
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "message": {"type": "string"},
                },
            },
            "Error": {
                "type": "object",
                "properties": {
                    "error": {"$ref": "#/components/schemas/ErrorBody"},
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
