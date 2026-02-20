import re
from apispecgen.parsers.base import BaseParser
from apispecgen.models import RouteInfo, HttpMethod, ParamInfo, ParamLocation


_MAPPING_RE = re.compile(
    r"""@(Get|Post|Put|Delete|Patch)Mapping(?:\(\"([^\"]*)\"\)|(?:\(\))|(?=\s))""",
    re.MULTILINE,
)

_REQUEST_MAPPING_RE = re.compile(
    r"""@RequestMapping\(\"([^\"]+)\"\)"""
)

_PARAM_RE = re.compile(
    r"""\{(\w+)\}"""
)

_METHOD_NAME_RE = re.compile(
    r"""public\s+\S+\s+(\w+)\s*\("""
)


class SpringParser(BaseParser):
    def parse(self) -> tuple[list[RouteInfo], dict]:
        routes = []
        files = self.find_source_files((".java",))

        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()

                # Find class-level @RequestMapping prefix
                prefix = ""
                rm = _REQUEST_MAPPING_RE.search(source)
                if rm:
                    prefix = rm.group(1)

                for match in _MAPPING_RE.finditer(source):
                    method = match.group(1).upper()
                    sub_path = match.group(2) or ""

                    if prefix and sub_path:
                        full_path = prefix.rstrip('/') + '/' + sub_path.lstrip('/')
                    elif prefix:
                        full_path = prefix
                    elif sub_path:
                        full_path = sub_path
                    else:
                        full_path = "/"

                    pos = match.start()
                    line_no = source[:pos].count(chr(10)) + 1

                    # Extract method name from line after
                    func_name = ""
                    after = source[match.end():]
                    fn_match = _METHOD_NAME_RE.search(after[:300])
                    if fn_match:
                        func_name = fn_match.group(1)

                    # Parse path params {name}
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
                        source_file=filepath,
                        source_line=line_no,
                    ))
            except OSError:
                continue

        return routes, {}
