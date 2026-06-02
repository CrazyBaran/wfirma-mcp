class WfirmaError(Exception):
    pass


class WfirmaAuthError(WfirmaError):
    pass


class WfirmaNotFoundError(WfirmaError):
    pass


class WfirmaValidationError(WfirmaError):
    pass


class WfirmaAccessDeniedError(WfirmaError):
    pass


class WfirmaApiError(WfirmaError):
    pass


ERROR_MAP: dict[str, type[WfirmaError]] = {
    "AUTH_FAILED": WfirmaAuthError,
    "NOT_FOUND": WfirmaNotFoundError,
    "INPUT_ERROR": WfirmaValidationError,
    "ACCESS_DENIED": WfirmaAccessDeniedError,
}
