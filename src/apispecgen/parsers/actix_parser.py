import re
from apispecgen.parsers.base import BaseParser
from apispecgen.models import RouteInfo, HttpMethod, ParamInfo, ParamLocation


_ROUTE_RE = re.compile(
    r"""#\[(get|post|put|delete|patch)\(\"([^\"]+)\"\)\]""",
    re.MULTILINE,
)

_PARAM_RE = re.compile(
    r"""\{(\w+)\}"""
)

_DOC_RE = re.compile(
    r"""///\s*(.+)"""
)

_FN_RE = re.compile(
    r"""async\s+fn\s+(\w+)"""
)


class ActixParser(BaseParser):
    def parse(self) -> tuple[list[RouteInfo], dict]:
        routes = []
        files = self.find_source_files((".rs",))

        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()
                lines = source.split(chr(10))

                for match in _ROUTE_RE.finditer(source):
                    method = match.group(1).upper()
                    path = match.group(2)

                    pos = match.start()
                    line_no = source[:pos].count(chr(10)) + 1

                    # Extract /// doc comments above
                    summary = ""
                    cur = line_no - 2
                    while cur >= 0:
                        stripped = lines[cur].strip()
                        dm = _DOC_RE.match(stripped)
                        if dm:
                            summary = dm.group(1).strip()
                            break
                        elif stripped == "":
                            cur -= 1
                            continue
                        else:
                            break
                        cur -= 1

                    # Extract function name from line after
                    func_name = ""
                    after = source[match.end():]
                    fn_match = _FN_RE.search(after[:200])
                    if fn_match:
                        func_name = fn_match.group(1)

                    # Parse path params {name}
                    params = []
                    for pm in _PARAM_RE.finditer(path):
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
                        path=path,
                        method=http_method,
                        function_name=func_name,
                        summary=summary,
                        parameters=params,
                        source_file=filepath,
                        source_line=line_no,
                    ))
            except OSError:
                continue

        return routes, {}
