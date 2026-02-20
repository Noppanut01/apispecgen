from apispecgen.models import RouteInfo, ParamLocation


def build_openapi(routes: list[RouteInfo], title: str = "API", version: str = "0.1.0", schemas: dict | None = None) -> dict:
    spec = {
        "openapi": "3.0.3",
        "info": {"title": title, "version": version},
        "paths": {},
    }

    if schemas:
        spec["components"] = {"schemas": schemas}

    for route in routes:
        path = route.path
        method = route.method.value

        if path not in spec["paths"]:
            spec["paths"][path] = {}

        operation: dict = {}

        if route.summary:
            operation["summary"] = route.summary
        if route.description:
            operation["description"] = route.description
        if route.function_name:
            operation["operationId"] = route.function_name
        if route.tags:
            operation["tags"] = route.tags

        params = []
        for p in route.parameters:
            if p.location == ParamLocation.BODY:
                continue
            param = {
                "name": p.name,
                "in": p.location.value,
                "required": p.required,
                "schema": {"type": p.param_type},
            }
            if p.description:
                param["description"] = p.description
            params.append(param)

        if params:
            operation["parameters"] = params

        if route.request_body_schema:
            operation["requestBody"] = {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": route.request_body_schema,
                    }
                },
            }

        responses: dict = {}
        status = str(route.response_status)
        if route.response_schema:
            responses[status] = {
                "description": "Successful response",
                "content": {
                    "application/json": {
                        "schema": route.response_schema,
                    }
                },
            }
        else:
            responses[status] = {"description": "Successful response"}
        operation["responses"] = responses

        spec["paths"][path][method] = operation

    return spec
