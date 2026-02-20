import csv
import io
import json
import yaml
from apispecgen.models import RouteInfo, ParamLocation


def to_yaml(spec: dict) -> str:
    return yaml.dump(spec, default_flow_style=False, sort_keys=False, allow_unicode=True)


def to_json(spec: dict) -> str:
    return json.dumps(spec, indent=2, ensure_ascii=False)


SUMMARY_COLUMNS = ["#", "Method", "Path", "Summary", "Status", "Tags"]


def to_csv(routes: list[RouteInfo]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(SUMMARY_COLUMNS)
    for i, r in enumerate(routes, 1):
        writer.writerow([
            i, r.method.value.upper(), r.path, r.summary,
            r.response_status, ", ".join(r.tags),
        ])
    return output.getvalue()


def _schema_to_rows(schema: dict, indent: int = 0) -> list[list[str]]:
    rows = []
    if not schema:
        return rows
    ref = schema.get("$ref", "")
    if ref:
        rows.append(["  " * indent + "$ref", ref, "", ""])
        return rows
    props = schema.get("properties", {})
    required = schema.get("required", [])
    for name, info in props.items():
        ptype = info.get("type", info.get("$ref", ""))
        req = "Yes" if name in required else "No"
        desc = info.get("description", "")
        rows.append(["  " * indent + name, ptype, req, desc])
        if "properties" in info:
            rows.extend(_schema_to_rows(info, indent + 1))
        if "items" in info:
            rows.extend(_schema_to_rows(info["items"], indent + 1))
    return rows


def _safe_sheet_name(method: str, path: str, index: int) -> str:
    name = f"{index}. {method} {path}"
    for ch in ["[", "]", ":", "*", "?", "/"]:
        name = name.replace(ch, "_")
    return name[:31]


def to_excel(routes: list[RouteInfo], filepath: str, schemas: dict | None = None) -> None:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise ImportError("openpyxl is required for Excel output. Install with: pip install openpyxl")

    wb = Workbook()
    schemas = schemas or {}

    # ===== Styles =====
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )
    header_font = Font(bold=True, color="FFFFFF", size=10)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    section_fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
    section_font = Font(bold=True, size=11, color="2B4C7E")
    label_font = Font(bold=True, size=10, color="333333")
    value_font = Font(size=10, color="333333")
    title_font = Font(bold=True, size=16, color="2B4C7E")
    subtitle_font = Font(size=11, color="666666")
    center = Alignment(horizontal="center", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center")
    wrap = Alignment(wrap_text=True, vertical="top")
    zebra_light = PatternFill(start_color="F2F7FB", end_color="F2F7FB", fill_type="solid")
    method_colors = {
        "GET": ("22A366", "E8F5E9"),
        "POST": ("E8A317", "FFF8E1"),
        "PUT": ("2B65D9", "E3F2FD"),
        "DELETE": ("D9534F", "FFEBEE"),
        "PATCH": ("9B59B6", "F3E5F5"),
    }

    def style_header_row(ws, row, cols, max_col=None):
        for col_idx, val in enumerate(cols, 1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center
            cell.border = thin_border

    def style_data_row(ws, row, values, is_odd=False):
        for col_idx, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.font = value_font
            cell.border = thin_border
            cell.alignment = left_align
            if is_odd:
                cell.fill = zebra_light

    def write_section_title(ws, row, title, max_col=4):
        cell = ws.cell(row=row, column=1, value=title)
        cell.font = section_font
        for c in range(1, max_col + 1):
            ws.cell(row=row, column=c).fill = section_fill
            ws.cell(row=row, column=c).border = thin_border
        if max_col > 1:
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max_col)
        return row + 1

    def write_info_row(ws, row, key, value):
        cell_k = ws.cell(row=row, column=1, value=key)
        cell_k.font = label_font
        cell_k.alignment = left_align
        cell_k.border = thin_border
        cell_k.fill = PatternFill(start_color="F5F5F5", end_color="F5F5F5", fill_type="solid")
        cell_v = ws.cell(row=row, column=2, value=value)
        cell_v.font = value_font
        cell_v.alignment = left_align
        cell_v.border = thin_border
        # merge value across remaining cols
        for c in range(3, 5):
            ws.cell(row=row, column=c).border = thin_border
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=4)
        return row + 1

    def auto_width(ws, max_col):
        for col_idx in range(1, max_col + 1):
            max_len = 10
            letter = get_column_letter(col_idx)
            for row in ws.iter_rows(min_col=col_idx, max_col=col_idx, values_only=False):
                for cell in row:
                    if cell.value:
                        max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[letter].width = min(max_len + 4, 60)

    # ========================================
    # Sheet 1: Summary
    # ========================================
    ws = wb.active
    ws.title = "Summary"
    ws.sheet_properties.tabColor = "4472C4"

    # Title
    ws.cell(row=1, column=1, value="API Specification").font = title_font
    ws.merge_cells("A1:F1")
    ws.cell(row=2, column=1, value=f"{len(routes)} endpoint(s) detected").font = subtitle_font
    ws.merge_cells("A2:F2")
    ws.row_dimensions[1].height = 30
    ws.row_dimensions[3].height = 5

    # Headers row 4
    style_header_row(ws, 4, SUMMARY_COLUMNS)

    for i, r in enumerate(routes, 1):
        row = i + 4
        method = r.method.value.upper()
        fg_color, bg_color = method_colors.get(method, ("666666", "F5F5F5"))
        is_odd = i % 2 == 1

        # #
        cell = ws.cell(row=row, column=1, value=i)
        cell.alignment = center
        cell.border = thin_border
        cell.font = value_font
        if is_odd:
            cell.fill = zebra_light

        # Method with colored badge
        cell = ws.cell(row=row, column=2, value=method)
        cell.font = Font(bold=True, color="FFFFFF", size=10)
        cell.fill = PatternFill(start_color=fg_color, end_color=fg_color, fill_type="solid")
        cell.alignment = center
        cell.border = thin_border

        # Path, Summary, Status, Tags
        vals = [r.path, r.summary, r.response_status, ", ".join(r.tags)]
        for col_idx, val in enumerate(vals, 3):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.font = value_font
            cell.border = thin_border
            cell.alignment = left_align
            if is_odd:
                cell.fill = zebra_light

    auto_width(ws, 6)
    # Freeze header
    ws.freeze_panes = "A5"

    # ========================================
    # Per-route detail sheets
    # ========================================
    for i, r in enumerate(routes, 1):
        method = r.method.value.upper()
        sheet_name = _safe_sheet_name(method, r.path, i)
        fg_color, bg_color = method_colors.get(method, ("666666", "F5F5F5"))
        ws = wb.create_sheet(title=sheet_name)
        ws.sheet_properties.tabColor = fg_color

        # --- Title banner ---
        row = 1
        ws.row_dimensions[row].height = 35
        for c in range(1, 5):
            ws.cell(row=row, column=c).fill = PatternFill(start_color=fg_color, end_color=fg_color, fill_type="solid")
        cell = ws.cell(row=row, column=1, value=f"  {method}  {r.path}")
        cell.font = Font(bold=True, size=14, color="FFFFFF")
        cell.alignment = Alignment(vertical="center")
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=4)

        row = 2
        ws.row_dimensions[row].height = 5

        # --- General Info ---
        row = 3
        row = write_section_title(ws, row, "General Information")
        row = write_info_row(ws, row, "Method", method)
        row = write_info_row(ws, row, "Path", r.path)
        if r.summary:
            row = write_info_row(ws, row, "Summary", r.summary)
        if r.description and r.description != r.summary:
            row = write_info_row(ws, row, "Description", r.description)
        row = write_info_row(ws, row, "Status Code", r.response_status)
        if r.tags:
            row = write_info_row(ws, row, "Tags", ", ".join(r.tags))
        if r.function_name:
            row = write_info_row(ws, row, "Function", r.function_name)
        if r.source_file:
            row = write_info_row(ws, row, "Source", f"{r.source_file}:{r.source_line}")

        # --- Path Parameters ---
        path_params = [p for p in r.parameters if p.location == ParamLocation.PATH]
        if path_params:
            row += 1
            row = write_section_title(ws, row, "Path Parameters")
            style_header_row(ws, row, ["Name", "Type", "Required", "Description"])
            row += 1
            for idx, p in enumerate(path_params):
                style_data_row(ws, row, [p.name, p.param_type, "Yes" if p.required else "No", p.description], idx % 2 == 0)
                row += 1

        # --- Query Parameters ---
        query_params = [p for p in r.parameters if p.location == ParamLocation.QUERY]
        if query_params:
            row += 1
            row = write_section_title(ws, row, "Query Parameters")
            style_header_row(ws, row, ["Name", "Type", "Required", "Description"])
            row += 1
            for idx, p in enumerate(query_params):
                style_data_row(ws, row, [p.name, p.param_type, "Yes" if p.required else "No", p.description], idx % 2 == 0)
                row += 1

        # --- Request Body ---
        row += 1
        row = write_section_title(ws, row, "Request Body")
        if r.request_body_schema:
            ref = r.request_body_schema.get("$ref", "")
            if ref:
                model_name = ref.split("/")[-1]
                row = write_info_row(ws, row, "Schema", model_name)
                if model_name in schemas:
                    style_header_row(ws, row, ["Field", "Type", "Required", "Description"])
                    row += 1
                    schema_rows = _schema_to_rows(schemas[model_name])
                    for idx, sr in enumerate(schema_rows):
                        style_data_row(ws, row, sr, idx % 2 == 0)
                        row += 1
            else:
                row = write_info_row(ws, row, "Schema", json.dumps(r.request_body_schema, indent=2))
        else:
            row = write_info_row(ws, row, "Body", "N/A")

        # --- Response ---
        row += 1
        row = write_section_title(ws, row, "Response")
        row = write_info_row(ws, row, "Status Code", r.response_status)
        if r.response_schema:
            ref = r.response_schema.get("$ref", "")
            if ref:
                model_name = ref.split("/")[-1]
                row = write_info_row(ws, row, "Schema", model_name)
                if model_name in schemas:
                    style_header_row(ws, row, ["Field", "Type", "Required", "Description"])
                    row += 1
                    schema_rows = _schema_to_rows(schemas[model_name])
                    for idx, sr in enumerate(schema_rows):
                        style_data_row(ws, row, sr, idx % 2 == 0)
                        row += 1
            else:
                row = write_info_row(ws, row, "Schema", json.dumps(r.response_schema, indent=2))
        else:
            row = write_info_row(ws, row, "Body", "N/A")

        auto_width(ws, 4)
        # Freeze below title
        ws.freeze_panes = "A2"

    wb.save(filepath)
