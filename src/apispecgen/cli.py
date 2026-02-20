import sys
import os
import click
from apispecgen.detector import detect_framework
from apispecgen.openapi_builder import build_openapi
from apispecgen.output import to_yaml, to_json, to_csv, to_excel

FRAMEWORK_ALIASES = {
    # flask
    "flask": "flask",
    # fastapi
    "fastapi": "fastapi",
    "fast-api": "fastapi",
    # express
    "express": "express",
    "expressjs": "express",
    "express.js": "express",
    # spring
    "spring": "spring",
    "springboot": "spring",
    "spring-boot": "spring",
    "spring_boot": "spring",
    # aspnet
    "aspnet": "aspnet",
    "asp.net": "aspnet",
    "asp-net": "aspnet",
    "aspnetcore": "aspnet",
    "asp.net core": "aspnet",
    "asp.netcore": "aspnet",
    # actix
    "actix": "actix",
    "actix-web": "actix",
    "actix_web": "actix",
    # crow
    "crow": "crow",
}


def normalize_framework(name: str) -> str | None:
    return FRAMEWORK_ALIASES.get(name.lower().strip())


def get_parser(framework: str):
    if framework == "flask":
        from apispecgen.parsers.flask_parser import FlaskParser
        return FlaskParser
    elif framework == "fastapi":
        from apispecgen.parsers.fastapi_parser import FastAPIParser
        return FastAPIParser
    elif framework == "express":
        from apispecgen.parsers.express_parser import ExpressParser
        return ExpressParser
    elif framework == "crow":
        from apispecgen.parsers.crow_parser import CrowParser
        return CrowParser
    elif framework == "actix":
        from apispecgen.parsers.actix_parser import ActixParser
        return ActixParser
    elif framework == "spring":
        from apispecgen.parsers.spring_parser import SpringParser
        return SpringParser
    elif framework == "aspnet":
        from apispecgen.parsers.aspnet_parser import AspNetParser
        return AspNetParser
    else:
        return None


@click.command()
@click.argument("project_path", type=click.Path(exists=True))
@click.option("-o", "--output", "output_path", default=None, help="Output file path (default: stdout)")
@click.option("-f", "--format", "fmt", type=click.Choice(["yaml", "json", "csv", "excel"]), default="yaml", help="Output format")
@click.option("-F", "--framework", default=None, help="Force framework (skip auto-detection): flask, fastapi, express, spring, aspnet, actix, crow")
@click.option("--title", default=None, help="API title")
@click.option("--version", default="0.1.0", help="API version")
@click.option("--verbose", is_flag=True, help="Verbose output")
def main(project_path, output_path, fmt, framework, title, version, verbose):
    """Generate an OpenAPI spec from your projects source code."""
    project_path = os.path.abspath(project_path)

    if title is None:
        title = os.path.basename(project_path)

    if framework:
        detected_framework = normalize_framework(framework)
        if detected_framework is None:
            valid = "flask, fastapi, express, spring / spring-boot, aspnet / asp.net, actix / actix-web, crow"
            click.echo(f"Error: Unknown framework '{framework}'. Valid options: {valid}", err=True)
            sys.exit(2)
        entry_files = []
        if verbose:
            click.echo(f"Using forced framework: {detected_framework}", err=True)
    else:
        result = detect_framework(project_path)
        if result is None:
            click.echo("Error: Could not detect framework. Use --framework to specify.", err=True)
            sys.exit(2)
        detected_framework = result.framework
        entry_files = result.entry_files
        if verbose:
            click.echo(f"Detected: {result.framework} ({result.language}) confidence={result.confidence:.2f}", err=True)

    parser_cls = get_parser(detected_framework)
    if parser_cls is None:
        click.echo("Error: Unsupported framework", err=True)
        sys.exit(2)

    parser = parser_cls(project_path, entry_files)
    routes, schemas = parser.parse()

    if not routes:
        click.echo("Warning: No routes found.", err=True)

    if verbose:
        click.echo(f"Found {len(routes)} route(s)", err=True)

    # Excel requires a file path
    if fmt == "excel":
        if not output_path:
            output_path = title + ".xlsx"
        to_excel(routes, output_path, schemas=schemas)
        click.echo(f"Spec written to {output_path}", err=True)
        return

    if fmt == "csv":
        output = to_csv(routes)
    else:
        spec = build_openapi(routes, title=title, version=version, schemas=schemas)
        output = to_yaml(spec) if fmt == "yaml" else to_json(spec)

    if output_path:
        with open(output_path, "w") as f:
            f.write(output)
        click.echo(f"Spec written to {output_path}", err=True)
    else:
        click.echo(output)
