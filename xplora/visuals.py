"""Accessible standalone SVG charts for aggregate data quality measures."""
from html import escape
from pathlib import Path
from ._frame import check_frame


def missingness_chart(frame, path=None, *, max_columns=20):
    check_frame(frame)
    if not isinstance(max_columns, int) or not 1 <= max_columns <= 100:
        raise ValueError("max_columns must be between 1 and 100")
    counts = frame.isna().sum().sort_values(ascending=False, kind="stable").head(max_columns)
    height = 96 + max(1, len(counts))*34
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{height}" viewBox="0 0 840 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Missing values by column</title>',
             '<desc id="desc">Horizontal bars show the fraction of rows missing in each displayed column.</desc>',
             f'<rect width="840" height="{height}" fill="#f5f7fa" rx="12"/>',
             '<g font-family="Arial,sans-serif" fill="#203043">',
             '<text x="24" y="32" font-size="22" font-weight="700">Missing values by column</text>',
             f'<text x="24" y="55" font-size="13">Showing {len(counts)} of {len(frame.columns)} columns; {len(frame):,} rows.</text>']
    for i, (name, count) in enumerate(counts.items()):
        y = 75+i*34
        label = name if len(name) <= 30 else name[:27]+"..."
        share = int(count)/len(frame) if len(frame) else None
        parts += [f'<text x="24" y="{y+14}" font-size="13"><title>{escape(name)}</title>{escape(label)}</text>',
                  f'<rect x="265" y="{y}" width="430" height="18" rx="4" fill="#dbe3eb"/>',
                  f'<rect x="265" y="{y}" width="{430*(share or 0):.2f}" height="18" rx="4" fill="#256080"/>',
                  f'<text x="810" y="{y+14}" text-anchor="end" font-size="13">{format(share, ".1%") if share is not None else "N/A"}</text>']
    if not len(counts):
        parts.append('<text x="24" y="90" font-size="14">No columns to display.</text>')
    result = "\n".join(parts + ["</g>", "</svg>"]) + "\n"
    if path is not None:
        Path(path).write_text(result, encoding="utf-8")
    return result
