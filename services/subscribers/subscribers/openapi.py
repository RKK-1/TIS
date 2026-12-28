from flask import Flask, jsonify, render_template_string

OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {
        "title": "СеверЛинк Subscribers API",
        "description": "Управление учебными абонентами.",
        "version": "1.0.0",
    },
    "servers": [{"url": "/"}],
    "tags": [
        {"name": "system"},
        {"name": "subscribers"},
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
        "/api/v1/subscribers": {
            "get": {
                "tags": ["subscribers"],
                "summary": "Список абонентов",
                "operationId": "listSubscribers",
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "array",
                                    "items": {"$ref": "#/components/schemas/Subscriber"},
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "tags": ["subscribers"],
                "summary": "Регистрация абонента",
                "operationId": "createSubscriber",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/SubscriberCreate"},
                            "example": {
                                "subscriber_number": "+79001234567",
                                "subscriber_reference": "severlink-msk-001",
                                "tariff_code": "BASIC",
                                "status": "active",
                            },
                        }
                    },
                },
                "responses": {
                    "201": {
                        "description": "Created",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Subscriber"}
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
                        "description": "Duplicate number",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
                            }
                        },
                    },
                },
            },
        },
        "/api/v1/subscribers/{subscriber_id}": {
            "get": {
                "tags": ["subscribers"],
                "summary": "Абонент по id",
                "operationId": "getSubscriber",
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
                                "schema": {"$ref": "#/components/schemas/Subscriber"}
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
        "/api/v1/subscribers/{subscriber_id}/status": {
            "patch": {
                "tags": ["subscribers"],
                "summary": "Смена статуса",
                "operationId": "updateSubscriberStatus",
                "parameters": [
                    {
                        "name": "subscriber_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "integer", "example": 1},
                    }
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/StatusUpdate"},
                            "example": {"status": "suspended"},
                        }
                    },
                },
                "responses": {
                    "200": {
                        "description": "OK",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Subscriber"}
                            }
                        },
                    },
                    "400": {
                        "description": "Invalid status",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Error"}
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
    },
    "components": {
        "schemas": {
            "Subscriber": {
                "type": "object",
                "required": [
                    "id",
                    "subscriber_id",
                    "subscriber_number",
                    "subscriber_reference",
                    "tariff_code",
                    "status",
                ],
                "properties": {
                    "id": {"type": "integer", "example": 1},
                    "subscriber_id": {"type": "integer", "example": 1},
                    "subscriber_number": {"type": "string", "example": "+79001234567"},
                    "subscriber_reference": {
                        "type": "string",
                        "example": "severlink-msk-001",
                    },
                    "tariff_code": {"type": "string", "example": "BASIC"},
                    "status": {
                        "type": "string",
                        "enum": ["active", "suspended", "closed"],
                        "example": "active",
                    },
                },
            },
            "SubscriberCreate": {
                "type": "object",
                "required": [
                    "subscriber_number",
                    "subscriber_reference",
                    "tariff_code",
                ],
                "properties": {
                    "subscriber_number": {
                        "type": "string",
                        "example": "+79001234567",
                    },
                    "subscriber_reference": {
                        "type": "string",
                        "example": "severlink-msk-001",
                    },
                    "tariff_code": {"type": "string", "example": "BASIC"},
                    "status": {
                        "type": "string",
                        "enum": ["active", "suspended", "closed"],
                        "default": "active",
                        "example": "active",
                    },
                },
            },
            "StatusUpdate": {
                "type": "object",
                "required": ["status"],
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["active", "suspended", "closed"],
                        "example": "suspended",
                    }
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
