from dataclasses import dataclass, field
from enum import Enum


class HttpMethod(Enum):
    GET = "get"
    POST = "post"
    PUT = "put"
    DELETE = "delete"
    PATCH = "patch"


class ParamLocation(Enum):
    PATH = "path"
    QUERY = "query"
    HEADER = "header"
    BODY = "body"


@dataclass
class ParamInfo:
    name: str
    location: ParamLocation
    param_type: str = "string"
    required: bool = True
    description: str = ""


@dataclass
class RouteInfo:
    path: str
    method: HttpMethod
    function_name: str = ""
    summary: str = ""
    description: str = ""
    parameters: list[ParamInfo] = field(default_factory=list)
    request_body_schema: dict | None = None
    response_schema: dict | None = None
    response_status: int = 200
    tags: list[str] = field(default_factory=list)
    source_file: str = ""
    source_line: int = 0


@dataclass
class DetectionResult:
    framework: str
    language: str
    confidence: float
    entry_files: list[str] = field(default_factory=list)
