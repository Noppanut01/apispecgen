import re
from apispecgen.parsers.base import BaseParser
from apispecgen.models import RouteInfo, HttpMethod, ParamInfo, ParamLocation


_MINIMAL_RE = re.compile(
    r"""app\.Map(Get|Post|Put|Delete|Patch)\(\"([^\"]+)\"\s*,""",
    re.MULTILINE,
)

_CONTROLLER_RE = re.compile(
    r"""\[Http(Get|Post|Put|Delete|Patch)(?:\(\"([^\"]*)\"\))?\]""",
    re.MULTILINE,
)

_ROUTE_ATTR_RE = re.compile(
    r"""\[Route\(\"([^\"]+)\"\)\]"""
)

_CONTROLLER_CLASS_RE = re.compile(
    r"""class\s+(\w+)Controller\s*:"""
)

_PARAM_RE = re.compile(
    r"""\{(\w+)\}"""
)

_CS_METHOD_RE = re.compile(
    r"""public\s+\S+\s+(\w+)\s*\("""
)

_FROM_BODY_RE = re.compile(
    r"""\[FromBody\]\s+(\w+)"""
)

_GENERIC_RETURN_RE = re.compile(
    r"""public\s+(?:async\s+)?(?:Task<\s*)?(?:ActionResult|IActionResult)<([^>]+)>"""
)

_RETURN_STMT_RE = re.compile(
    r"""return\s+(NoContent|Created|Accepted|Ok|BadRequest|NotFound|Conflict|UnprocessableEntity)\s*[;(]"""
)

_RESULTS_RE = re.compile(
    r"""Results\.(NoContent|Created|Accepted|Ok|BadRequest|NotFound)\s*[;(]"""
)

_STATUS_MAP = {
    "Ok": 200, "Created": 201, "Accepted": 202, "NoContent": 204,
    "BadRequest": 400, "NotFound": 404, "Conflict": 409, "UnprocessableEntity": 422,
}

_CS_PRIMITIVES = {"object", "string", "int", "long", "bool", "float", "double", "decimal", "dynamic"}


class AspNetParser(BaseParser):
    def parse(self) -> tuple[list[RouteInfo], dict]:
        routes = []
        files = self.find_source_files((".cs",))

        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()

                # --- Minimal API style ---
                for match in _MINIMAL_RE.finditer(source):
                    method = match.group(1).upper()
                    path = match.group(2)

                    pos = match.start()
                    line_no = source[:pos].count(chr(10)) + 1

                    params = []
                    for pm in _PARAM_RE.finditer(path):
                        params.append(ParamInfo(
                            name=pm.group(1),
                            location=ParamLocation.PATH,
                            param_type="string",
                            required=True,
                        ))

                    # Detect response status from Results.X on the same line
                    line_end = source.find(chr(10), match.end())
                    line = source[match.end():line_end] if line_end != -1 else source[match.end():match.end() + 300]
                    rs_match = _RESULTS_RE.search(line)
                    response_status = _STATUS_MAP.get(rs_match.group(1), 200) if rs_match else 200

                    try:
                        http_method = HttpMethod(method.lower())
                    except ValueError:
                        continue

                    routes.append(RouteInfo(
                        path=path,
                        method=http_method,
                        parameters=params,
                        response_status=response_status,
                        source_file=filepath,
                        source_line=line_no,
                    ))

                # --- Controller style ---
                route_match = _ROUTE_ATTR_RE.search(source)
                class_match = _CONTROLLER_CLASS_RE.search(source)
                prefix = ""
                if route_match:
                    prefix = route_match.group(1)
                    if class_match and "[controller]" in prefix:
                        controller_name = class_match.group(1).lower()
                        prefix = prefix.replace("[controller]", controller_name)
                    if not prefix.startswith("/"):
                        prefix = "/" + prefix

                for match in _CONTROLLER_RE.finditer(source):
                    method = match.group(1).upper()
                    sub_path = match.group(2) or ""

                    if prefix and sub_path:
                        full_path = prefix.rstrip('/') + '/' + sub_path.lstrip('/')
                    elif prefix:
                        full_path = prefix
                    elif sub_path:
                        full_path = "/" + sub_path if not sub_path.startswith("/") else sub_path
                    else:
                        full_path = "/"

                    pos = match.start()
                    line_no = source[:pos].count(chr(10)) + 1

                    # Extract method name, body schema, and response info
                    func_name = ""
                    request_body_schema = None
                    response_schema = None
                    response_status = 200
                    after = source[match.end():]
                    fn_match = _CS_METHOD_RE.search(after[:300])
                    if fn_match:
                        func_name = fn_match.group(1)

                        # Check for generic return type: ActionResult<T>
                        rt_match = _GENERIC_RETURN_RE.search(after[:fn_match.end()])
                        if rt_match:
                            type_name = rt_match.group(1).strip()
                            if type_name not in _CS_PRIMITIVES:
                                response_schema = {"$ref": f"#/components/schemas/{type_name}"}
                            else:
                                response_schema = {"type": "object"}

                        # Look for [FromBody] inside the method signature
                        sig_end = after.find(")", fn_match.end())
                        sig = after[fn_match.end():sig_end + 1] if sig_end != -1 else after[fn_match.end():fn_match.end() + 300]
                        body_match = _FROM_BODY_RE.search(sig)
                        if body_match:
                            type_name = body_match.group(1)
                            if type_name in _CS_PRIMITIVES:
                                request_body_schema = {"type": "object"}
                            else:
                                request_body_schema = {"$ref": f"#/components/schemas/{type_name}"}

                        # Detect response status from return statement in method body
                        method_open = after.find("{", fn_match.end())
                        if method_open != -1:
                            method_snippet = after[method_open:method_open + 400]
                            rs_match = _RETURN_STMT_RE.search(method_snippet)
                            if rs_match:
                                response_status = _STATUS_MAP.get(rs_match.group(1), 200)

                    params = []
                    for pm in _PARAM_RE.finditer(full_path):
                        params.append(ParamInfo(
                            name=pm.group(1),
                            location=ParamLocation.PATH,
                            param_type="string",
                            required=True,
                        ))

                    try:
                        http_method = HttpMethod(method.lower())
                    except ValueError:
                        continue

                    routes.append(RouteInfo(
                        path=full_path,
                        method=http_method,
                        function_name=func_name,
                        parameters=params,
                        request_body_schema=request_body_schema,
                        response_schema=response_schema,
                        response_status=response_status,
                        source_file=filepath,
                        source_line=line_no,
                    ))
            except OSError:
                continue

        return routes, {}
