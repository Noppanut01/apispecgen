import re
from apispecgen.parsers.base import BaseParser
from apispecgen.models import RouteInfo, HttpMethod, ParamInfo, ParamLocation


CROW_TYPE_MAP = {
    "int": "integer",
    "uint": "integer",
    "double": "number",
    "string": "string",
}

_ROUTE_RE = re.compile(
    r"""CROW_ROUTE\s*\(\s*\w+\s*,\s*"([^"]+)"\s*\)\s*\.\s*methods\s*\(\s*"(\w+)"_method\s*\)""",
    re.MULTILINE,
)

_COMMENT_RE = re.compile(
    r"""//\s*(.+)"""
)

_PARAM_RE = re.compile(
    r"""<(\w+)>"""
)


class CrowParser(BaseParser):
    def parse(self) -> tuple[list[RouteInfo], dict]:
        routes = []
        files = self.find_source_files((".cpp", ".h", ".hpp", ".cc"))

        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()
                lines = source.split(chr(10))

                for match in _ROUTE_RE.finditer(source):
                    path = match.group(1)
                    method = match.group(2).upper()

                    pos = match.start()
                    line_no = source[:pos].count(chr(10)) + 1

                    # Extract comment from line above
                    summary = ""
                    if line_no >= 2:
                        prev_line = lines[line_no - 2].strip()
                        cm = _COMMENT_RE.match(prev_line)
                        if cm:
                            summary = cm.group(1).strip()

                    # Parse path params: <int>, <string>, etc
                    params = []
                    param_idx = 0
                    for pm in _PARAM_RE.finditer(path):
                        param_idx += 1
                        ptype_str = pm.group(1)
                        ptype = CROW_TYPE_MAP.get(ptype_str, "string")
                        params.append(ParamInfo(
                            name=f"param{param_idx}",
                            location=ParamLocation.PATH,
                            param_type=ptype,
                            required=True,
                        ))

                    # Convert <type> to {paramN}
                    idx = [0]
                    def repl(m):
                        idx[0] += 1
                        return '{' + f'param{idx[0]}' + '}'
                    openapi_path = _PARAM_RE.sub(repl, path)

                    try:
                        http_method = HttpMethod(method.lower())
                    except ValueError:
                        continue

                    routes.append(RouteInfo(
                        path=openapi_path,
                        method=http_method,
                        summary=summary,
                        parameters=params,
                        source_file=filepath,
                        source_line=line_no,
                    ))
            except OSError:
                continue

        return routes, {}
