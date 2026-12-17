"""Local catalogue CLI. Run with python -m maestro_assistent_ai.catalog."""

import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from .adapters.maestro_mcp.client import MaestroMcpClient
from .adapters.maestro_mcp.config import McpProcessConfig
from .domain.catalog import review, validate_catalog

CACHE = Path("data/maestro_operations_all.json")


def save(data):
    validate_catalog(data)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=CACHE.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(CACHE)
    finally:
        temp.unlink(missing_ok=True)


def connect():
    return MaestroMcpClient(McpProcessConfig.from_environment())


def show(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("import").add_argument("file", type=Path)
    commands.add_parser("refresh")
    commands.add_parser("status")
    commands.add_parser("models")
    commands.add_parser("describe").add_argument("operation_id")
    search = commands.add_parser("search")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--domain")
    search.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        if args.action in ("status", "models"):
            with connect() as client:
                show(client.get_status() if args.action == "status" else client.list_models())
            return
        if args.action == "refresh":
            with connect() as client:
                data = client.catalog()
            save(data)
        elif args.action == "import":
            data = json.loads(args.file.read_text(encoding="utf-8-sig"))
            save(data)
        else:
            data = json.loads(CACHE.read_text(encoding="utf-8"))
        rows = validate_catalog(data)
        if args.action == "describe":
            if not any(row["operation_id"] == args.operation_id for row in rows):
                parser.error("Unbekannte operation_id. Katalog aktualisieren.")
            with connect() as client:
                show(client.describe_operation(args.operation_id))
        elif args.action == "search":
            for row in rows:
                if args.domain and str(row.get("domain")).casefold() != args.domain.casefold():
                    continue
                if args.scope and row.get("scope") != args.scope:
                    continue
                fields = ("operation_id", "domain", "method", "path", "scope", "summary")
                line = " | ".join(str(row.get(k, "?")) for k in fields)
                if args.query.casefold() in line.casefold():
                    print(json.dumps(line, ensure_ascii=False), review(row))
        else:
            print(len(rows), "Operationen gespeichert in", CACHE)
            show(Counter(str(row.get("domain", "?")) for row in rows))
    except (ValueError, RuntimeError, OSError, TimeoutError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
