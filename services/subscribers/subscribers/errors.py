from flask import Flask, jsonify


class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError):
        return (
            jsonify({"error": {"code": exc.code, "message": exc.message}}),
            exc.status_code,
        )

    @app.errorhandler(404)
    def handle_not_found(_exc):
        return (
            jsonify(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Ресурс не найден",
                    }
                }
            ),
            404,
        )

    @app.errorhandler(405)
    def handle_method_not_allowed(_exc):
        return (
            jsonify(
                {
                    "error": {
                        "code": "METHOD_NOT_ALLOWED",
                        "message": "Метод не поддерживается",
                    }
                }
            ),
            405,
        )

    @app.errorhandler(413)
    def handle_too_large(_exc):
        return (
            jsonify(
                {
                    "error": {
                        "code": "PAYLOAD_TOO_LARGE",
                        "message": "Тело запроса слишком большое",
                    }
                }
            ),
            413,
        )

    @app.errorhandler(Exception)
    def handle_unexpected(_exc):
        app.logger.exception("unexpected_error")
        return (
            jsonify(
                {
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "Внутренняя ошибка сервиса",
                    }
                }
            ),
            500,
        )
