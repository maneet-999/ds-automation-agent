"""
Ingestion module.
Loads a CSV, validates it, returns a DataFrame and a basic summary dict.
"""
import os
from typing import Tuple

import pandas as pd


MAX_FILE_MB = 200
MAX_ROWS    = 500_000

# Strategies tried in order — (encoding, engine, extra_kwargs)
# C engine: fastest but strict.  Python engine: slower but more forgiving.
_STRATEGIES = []
for _enc in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
    _STRATEGIES.append((_enc, "c",      {"low_memory": False}))
for _enc in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
    _STRATEGIES.append((_enc, "python", {}))
for _enc in ("utf-8", "latin-1"):
    _STRATEGIES.append((_enc, "python", {"on_bad_lines": "skip"}))
# Auto-detect delimiter (semicolon, tab, pipe)
for _enc in ("utf-8", "utf-8-sig", "latin-1"):
    _STRATEGIES.append((_enc, "python", {"sep": None, "on_bad_lines": "skip"}))


def load(file_path: str) -> Tuple[pd.DataFrame, dict]:
    _validate_file(file_path)
    df = _read_csv(file_path)
    summary = _summarize(df, file_path)
    return df, summary


# ── private ───────────────────────────────────────────────────────────────────

def _validate_file(path: str) -> None:
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    if not path.lower().endswith(".csv"):
        raise ValueError("Only CSV files are supported.")
    size_mb = os.path.getsize(path) / (1024 ** 2)
    if size_mb > MAX_FILE_MB:
        raise ValueError(f"File too large ({size_mb:.1f} MB). Limit is {MAX_FILE_MB} MB.")


def _read_csv(path: str) -> pd.DataFrame:
    last_err = None

    for enc, engine, kwargs in _STRATEGIES:
        try:
            df = pd.read_csv(path, encoding=enc, engine=engine, **kwargs)

            if df.empty or len(df.columns) == 0:
                last_err = "Empty result"
                continue

            # Size guard — our own ValueError, always propagate
            if len(df) > MAX_ROWS:
                raise ValueError(
                    f"Dataset has {len(df):,} rows — limit is {MAX_ROWS:,}. "
                    "Trim the file and re-upload."
                )

            # If only 1 column came back without auto-sep, delimiter was wrong
            if len(df.columns) == 1 and "sep" not in kwargs:
                last_err = "Single column — possible non-comma delimiter"
                continue

            return df

        except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
            # Malformed rows, buffer overflow, tokenisation errors — try next strategy
            last_err = str(e).splitlines()[0]
            continue
        except UnicodeDecodeError as e:
            last_err = f"Encoding error ({enc}): {e}"
            continue
        except ValueError as e:
            raise   # only our own size-limit error reaches here
        except Exception as e:
            last_err = str(e)
            continue

    raise ValueError(
        f"Could not parse the CSV file. Last error: {last_err}. "
        "Try opening in Excel and re-saving as 'CSV UTF-8 (comma delimited)'."
    )


def _summarize(df: pd.DataFrame, path: str) -> dict:
    size_mb = os.path.getsize(path) / (1024 ** 2)
    return {
        "n_rows":          int(len(df)),
        "n_cols":          int(len(df.columns)),
        "columns":         list(df.columns),
        "dtypes":          {col: str(df[col].dtype) for col in df.columns},
        "file_size_mb":    round(size_mb, 3),
        "memory_usage_mb": round(df.memory_usage(deep=True).sum() / (1024 ** 2), 3),
    }
