"""Read-only, version-scoped record selection for the REST layer."""

import pandas as pd

from services.dataset_profiling import json_value, missing_mask
from services.import_validation import ImportValidationError


def browse_records(frame, query):
    for column in (query.filter_column, query.sort_column):
        if column is not None and column not in frame.columns:
            raise ImportValidationError("INVALID_COLUMN", "Select a column from this dataset version.")
    if (query.filter_column is None) != (query.filter_value is None):
        raise ImportValidationError("INVALID_FILTER", "Supply both a filter column and a filter value.")

    if query.search:
        needle = query.search.casefold()
        matches = pd.Series(False, index=frame.index)
        for column in frame.columns:
            matches |= frame[column].astype("string").str.casefold().str.contains(needle, regex=False, na=False)
        frame = frame.loc[matches]
    if query.filter_column is not None:
        column = frame[query.filter_column]
        mask = (column.astype("string").str.casefold().eq(query.filter_value.casefold()).fillna(False)
                if query.filter_value else missing_mask(column))
        frame = frame.loc[mask]
    if query.sort_column is not None:
        try:
            frame = frame.sort_values(query.sort_column, ascending=query.sort_direction == "asc", kind="stable")
        except TypeError:
            # Incompatible scalar types have no common ordering. Sort those as display text.
            frame = frame.sort_values(query.sort_column, key=lambda column: column.astype("string").str.casefold(),
                                      ascending=query.sort_direction == "asc", kind="stable")

    start = (query.page - 1) * query.page_size
    # Limit returned cell count for wide files and truncate display-only text.
    page = frame.iloc[start:start + query.page_size]
    return {
        "columns": frame.columns.tolist(),
        "rows": [[json_value(value, max_text=256) for value in row]
                 for row in page.itertuples(index=False, name=None)],
        "page": query.page, "page_size": query.page_size, "total": len(frame),
        "text_character_limit": 256,
    }
