import re
from apispecgen.parsers.base import BaseParser
from apispecgen.models import RouteInfo, HttpMethod, ParamInfo, ParamLocation


_ROUTE_RE = r"""(?:app|router|route)\.\s*(get|post|put|delete|patch)\s*\(\s*['"]([^'"]+)['"]"""
METHOD_PATTERN = re.compile(_ROUTE_RE, re.MULTILINE)


class ExpressParser(BaseParser):
    def parse(self) -> tuple[list[RouteInfo], dict]:
        routes = []
        files = self.find_source_files((".js", ".ts", ".mjs"))

        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()

                for match in METHOD_PATTERN.finditer(source):
                    method = match.group(1).upper()
                    path = match.group(2)

                    pos = match.start()
                    line_no = source[:pos].count(chr(10)) + 1

                    params = []
                    for pm in re.finditer(r":([a-zA-Z_]\w*)", path):
                        params.append(ParamInfo(
                            name=pm.group(1),
                            location=ParamLocation.PATH,
                            param_type="string",
                            required=True,
                        ))
                    openapi_path = re.sub(
                        r":([a-zA-Z_]\w*)",
                        lambda m: '{' + m.group(1) + '}',
                        path,
                    )

                    http_method = HttpMethod(method.lower())
                    routes.append(RouteInfo(
                        path=openapi_path,
                        method=http_method,
                        parameters=params,
                        source_file=filepath,
                        source_line=line_no,
                    ))
            except OSError:
                continue

        return routes, {}
