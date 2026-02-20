import ast
import re
from apispecgen.parsers.base import BaseParser
from apispecgen.models import RouteInfo, HttpMethod, ParamInfo, ParamLocation


FLASK_TYPE_MAP = {
    'int': 'integer',
    'float': 'number',
    'string': 'string',
    'path': 'string',
    'uuid': 'string',
}

METHOD_ATTRS = {'get', 'post', 'put', 'delete', 'patch', 'route'}


class FlaskRouteVisitor(ast.NodeVisitor):
    def __init__(self, source_file: str):
        self.source_file = source_file
        self.routes: list[RouteInfo] = []
        self.blueprints: dict[str, str] = {}

    def visit_Assign(self, node: ast.Assign):
        # Detect blueprint: bp = Blueprint('name', __name__, url_prefix='/api')
        if (isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == 'Blueprint'):
            var_name = None
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                var_name = node.targets[0].id
            prefix = ''
            for kw in node.value.keywords:
                if kw.arg == 'url_prefix' and isinstance(kw.value, ast.Constant):
                    prefix = kw.value.value
            if var_name:
                self.blueprints[var_name] = prefix
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            func = decorator.func
            if not isinstance(func, ast.Attribute):
                continue
            if func.attr not in METHOD_ATTRS:
                continue

            obj_name = ''
            if isinstance(func.value, ast.Name):
                obj_name = func.value.id

            # Get path from first argument
            if not decorator.args or not isinstance(decorator.args[0], ast.Constant):
                continue
            path = decorator.args[0].value

            # Get methods
            methods = []
            if func.attr == 'route':
                methods = ['GET']
                for kw in decorator.keywords:
                    if kw.arg == 'methods' and isinstance(kw.value, (ast.List, ast.Tuple)):
                        methods = []
                        for elt in kw.value.elts:
                            if isinstance(elt, ast.Constant):
                                methods.append(elt.value.upper())
            else:
                methods = [func.attr.upper()]

            # Blueprint prefix
            prefix = self.blueprints.get(obj_name, '')

            # Parse path parameters: <type:name> or <name>
            full_path = prefix.rstrip('/') + '/' + path.lstrip('/') if prefix else path
            params = []
            for match in re.finditer(r'<(?:(\w+):)?(\w+)>', full_path):
                ptype = match.group(1) or 'string'
                pname = match.group(2)
                params.append(ParamInfo(
                    name=pname,
                    location=ParamLocation.PATH,
                    param_type=FLASK_TYPE_MAP.get(ptype, 'string'),
                    required=True,
                ))
            # Convert Flask path to OpenAPI: <int:id> -> {id}
            openapi_path = re.sub(r'<(?:\w+:)?(\w+)>', lambda m: '{' + m.group(1) + '}', full_path)

            # Docstring
            docstring = ast.get_docstring(node) or ''

            for method in methods:
                http_method = HttpMethod(method.lower())
                self.routes.append(RouteInfo(
                    path=openapi_path,
                    method=http_method,
                    function_name=node.name,
                    summary=docstring.split(chr(10))[0] if docstring else '',
                    description=docstring,
                    parameters=params,
                    source_file=self.source_file,
                    source_line=node.lineno,
                ))

        self.generic_visit(node)


class FlaskParser(BaseParser):
    def parse(self) -> tuple[list[RouteInfo], dict]:
        routes = []
        files = self.find_source_files(('.py',))
        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()
                tree = ast.parse(source, filename=filepath)
                visitor = FlaskRouteVisitor(filepath)
                visitor.visit(tree)
                routes.extend(visitor.routes)
            except (SyntaxError, OSError):
                continue
        return routes, {}
