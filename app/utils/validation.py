"""
Small request-validation helpers shared across route modules.

Every route that accepts numeric JSON fields was previously calling
float()/int() directly on user input, which raises an uncaught
ValueError (-> raw 500 HTML page) for anything non-numeric. These
helpers turn that into a clean 400 JSON error instead.
"""


class ValidationError(ValueError):
    """Raised when a request payload fails validation. Caught by route handlers."""


def safe_float(payload: dict, field: str, default=None, required: bool = True) -> float:
    value = payload.get(field, default)
    if value is None:
        if required:
            raise ValidationError(f"'{field}' is required and must be a number")
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field}' must be a number, got {value!r}")


def safe_int(payload: dict, field: str, default=None, required: bool = True) -> int:
    value = payload.get(field, default)
    if value is None:
        if required:
            raise ValidationError(f"'{field}' is required and must be a whole number")
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        raise ValidationError(f"'{field}' must be a whole number, got {value!r}")
