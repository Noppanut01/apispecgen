import ast
import re
from apispecgen.parsers.base import BaseParser
from apispecgen.models import RouteInfo, HttpMethod, ParamInfo, ParamLocation


PYTHON_TYPE_MAP = {
    'str': 'string',
    'int': 'integer',
    'float': 'number',
    'bool': 'boolean',
}

METHOD_ATTRS = {'get', 'post', 'put', 'delete', 'patch'}


class PydanticModelExtractor(ast.NodeVisitor):
    """Extract Pydantic BaseModel schemas."""

    def __init__(self):
        self.models: dict[str, dict] = {}

    def visit_ClassDef(self, node: ast.ClassDef):
        is_base_model = any(
            (isinstance(b, ast.Name) and b.id == 'BaseModel')
            or (isinstance(b, ast.Attribute) and b.attr == 'BaseModel')
            for b in node.bases
        )
        if not is_base_model:
            self.generic_visit(node)
            return

        properties = {}
        required = []
        for stmt in node.body:
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                field_name = stmt.target.id
                field_type = self._resolve_type(stmt.annotation)
                properties[field_name] = field_type
                if stmt.value is None:
                    required.append(field_name)

        schema = {'type': 'object', 'properties': properties}
        if required:
            schema['required'] = required
        self.models[node.name] = schema
        self.generic_visit(node)

    def _resolve_type(self, annotation) -> dict:
        if isinstance(annotation, ast.Name):
            if annotation.id in PYTHON_TYPE_MAP:
                return {'type': PYTHON_TYPE_MAP[annotation.id]}
            return {'$ref': f'#/components/schemas/{annotation.id}'}
        if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
            if annotation.value in PYTHON_TYPE_MAP:
                return {'type': PYTHON_TYPE_MAP[annotation.value]}
            return {'$ref': f'#/components/schemas/{annotation.value}'}
        if isinstance(annotation, ast.Subscript):
            if isinstance(annotation.value, ast.Name):
                if annotation.value.id == 'list' or annotation.value.id == 'List':
                    return {'type': 'array', 'items': self._resolve_type(annotation.slice)}
                if annotation.value.id == 'Optional':
                    return self._resolve_type(annotation.slice)
        return {'type': 'string'}


class FastAPIRouteVisitor(ast.NodeVisitor):
    def __init__(self, source_file: str, models: dict[str, dict]):
        self.source_file = source_file
        self.routes: list[RouteInfo] = []
        self.models = models
        self.router_prefixes: dict[str, str] = {}

    def visit_Assign(self, node: ast.Assign):
        if (isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == 'APIRouter'):
            var_name = None
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                var_name = node.targets[0].id
            prefix = ''
            for kw in node.value.keywords:
                if kw.arg == 'prefix' and isinstance(kw.value, ast.Constant):
                    prefix = kw.value.value
            if var_name:
                self.router_prefixes[var_name] = prefix
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._process_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._process_function(node)
        self.generic_visit(node)

    def _process_function(self, node):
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

            if not decorator.args or not isinstance(decorator.args[0], ast.Constant):
                continue
            path = decorator.args[0].value

            method = func.attr.upper()

            # Router prefix
            prefix = self.router_prefixes.get(obj_name, '')
            full_path = prefix.rstrip('/') + '/' + path.lstrip('/') if prefix else path

            # Decorator kwargs
            response_model = None
            response_status = 200
            tags = []
            for kw in decorator.keywords:
                if kw.arg == 'response_model' and isinstance(kw.value, ast.Name):
                    response_model = kw.value.id
                elif kw.arg == 'status_code' and isinstance(kw.value, ast.Constant):
                    response_status = kw.value.value
                elif kw.arg == 'tags' and isinstance(kw.value, (ast.List, ast.Tuple)):
                    for elt in kw.value.elts:
                        if isinstance(elt, ast.Constant):
                            tags.append(elt.value)

            # Parse function arguments for params
            path_param_names = set(re.findall(r'\{(\w+)\}', full_path))
            params = []
            request_body_schema = None

            for arg in node.args.args:
                if arg.arg in ('self', 'cls'):
                    continue
                annotation = arg.annotation
                if annotation is None:
                    continue

                # Check if it is a known Pydantic model
                if isinstance(annotation, ast.Name) and annotation.id in self.models:
                    request_body_schema = {'$ref': f'#/components/schemas/{annotation.id}'}
                    continue

                # Path param
                if arg.arg in path_param_names:
                    param_type = 'string'
                    if isinstance(annotation, ast.Name) and annotation.id in PYTHON_TYPE_MAP:
                        param_type = PYTHON_TYPE_MAP[annotation.id]
                    params.append(ParamInfo(
                        name=arg.arg,
                        location=ParamLocation.PATH,
                        param_type=param_type,
                        required=True,
                    ))
                else:
                    # Query param
                    param_type = 'string'
                    if isinstance(annotation, ast.Name) and annotation.id in PYTHON_TYPE_MAP:
                        param_type = PYTHON_TYPE_MAP[annotation.id]
                    has_default = False
                    for d_idx, default in enumerate(reversed(node.args.defaults)):
                        arg_idx = len(node.args.args) - 1 - d_idx
                        if arg_idx >= 0 and node.args.args[arg_idx].arg == arg.arg:
                            has_default = True
                    params.append(ParamInfo(
                        name=arg.arg,
                        location=ParamLocation.QUERY,
                        param_type=param_type,
                        required=not has_default,
                    ))

            # Response schema
            response_schema = None
            if response_model and response_model in self.models:
                response_schema = {'$ref': f'#/components/schemas/{response_model}'}

            docstring = ast.get_docstring(node) or ''

            http_method = HttpMethod(method.lower())
            self.routes.append(RouteInfo(
                path=full_path,
                method=http_method,
                function_name=node.name,
                summary=docstring.split('\n')[0] if docstring else '',
                description=docstring,
                parameters=params,
                request_body_schema=request_body_schema,
                response_schema=response_schema,
                response_status=response_status,
                tags=tags,
                source_file=self.source_file,
                source_line=node.lineno,
            ))


class FastAPIParser(BaseParser):
    def parse(self) -> tuple[list[RouteInfo], dict]:
        routes = []
        all_models: dict[str, dict] = {}
        files = self.find_source_files(('.py',))

        # First pass: extract Pydantic models
        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()
                tree = ast.parse(source, filename=filepath)
                extractor = PydanticModelExtractor()
                extractor.visit(tree)
                all_models.update(extractor.models)
            except (SyntaxError, OSError):
                continue

        # Second pass: extract routes
        for filepath in files:
            try:
                with open(filepath) as f:
                    source = f.read()
                tree = ast.parse(source, filename=filepath)
                visitor = FastAPIRouteVisitor(filepath, all_models)
                visitor.visit(tree)
                routes.extend(visitor.routes)
            except (SyntaxError, OSError):
                continue

        return routes, all_models
