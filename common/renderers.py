from rest_framework.renderers import JSONRenderer


class StandardRenderer(JSONRenderer):
    

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = renderer_context.get("response") if renderer_context else None

        if response is not None and response.status_code >= 400:
            error_code = self._extract_error_code(data)
            wrapped = {"error": error_code}
        else:
            wrapped = data

        return super().render(wrapped, accepted_media_type, renderer_context)

    @staticmethod
    def _extract_error_code(data):
        if isinstance(data, dict):
            detail = data.get("detail")
            if detail is not None:
                # Nested field validation: {"detail": {"field": [ErrorDetail(...)]}}
                if isinstance(detail, dict):
                    for value in detail.values():
                        if isinstance(value, list) and value:
                            item = value[0]
                            code = getattr(item, "code", None)
                            return code if code else str(item)
                    return "VALIDATION_ERROR"
                # Single ErrorDetail or plain string
                code = getattr(detail, "code", None)
                return code if code else str(detail)
            # Fallback: bare field errors without detail wrapper
            for value in data.values():
                if isinstance(value, list) and value:
                    item = value[0]
                    code = getattr(item, "code", None)
                    return code if code else str(item)
        return str(data) if data else "UNKNOWN_ERROR"
