from datetime import datetime, date


def print_header(title: str) -> None:
    print("\n" + "=" * 64)
    print(f"  {title}")
    print("=" * 64)


def print_table(headers: list, rows: list) -> None:
    if not rows:
        print("  (No records found.)")
        return
    str_rows = [[str(c) if c is not None else "-" for c in r] for r in rows]
    widths = [len(str(h)) for h in headers]
    for r in str_rows:
        for i, val in enumerate(r):
            if i < len(widths):
                widths[i] = max(widths[i], len(val))
    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    line = "-+-".join("-" * w for w in widths)
    print("  " + fmt.format(*headers))
    print("  " + line)
    for r in str_rows:
        print("  " + fmt.format(*r))


def prompt_str(label: str, default=None, allow_empty: bool = False) -> str:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        val = input(f"  {label}{suffix}: ").strip()
        if not val and default is not None:
            return default
        if val or allow_empty:
            return val
        print("  Input cannot be empty. Please try again.")


def prompt_int(label: str, default=None, min_val=None, max_val=None) -> int:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"  {label}{suffix}: ").strip()
        if not raw and default is not None:
            val = int(default)
        else:
            try:
                val = int(raw)
            except ValueError:
                print("  Please enter a valid integer.")
                continue
        if min_val is not None and val < min_val:
            print(f"  Value must be >= {min_val}.")
            continue
        if max_val is not None and val > max_val:
            print(f"  Value must be <= {max_val}.")
            continue
        return val


def prompt_float(label: str, default=None, min_val=None, max_val=None) -> float:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"  {label}{suffix}: ").strip()
        if not raw and default is not None:
            val = float(default)
        else:
            try:
                val = float(raw)
            except ValueError:
                print("  Please enter a valid number.")
                continue
        if min_val is not None and val < min_val:
            print(f"  Value must be >= {min_val}.")
            continue
        if max_val is not None and val > max_val:
            print(f"  Value must be <= {max_val}.")
            continue
        return val


def prompt_bool(label: str, default: bool = True) -> bool:
    hint = "Y/n" if default else "y/N"
    while True:
        raw = input(f"  {label} ({hint}): ").strip().lower()
        if not raw:
            return default
        if raw in {"y", "yes", "true", "1"}:
            return True
        if raw in {"n", "no", "false", "0"}:
            return False
        print("  Please enter y or n.")


def prompt_date(label: str, default: date) -> date:
    while True:
        raw = input(f"  {label} (YYYY-MM-DD) [{default.isoformat()}]: ").strip()
        if not raw:
            return default
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            print("  Invalid date format. Use YYYY-MM-DD.")
