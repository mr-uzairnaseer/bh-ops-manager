#!/usr/bin/env python3
"""
Excel Client: openpyxl wrapper for Land_Subdivision_Opportunities.xlsx
Provides read/write access to all tabs:
  - Active Listings
  - HOT LEADS - Call Today
  - Market Comps (2-5 Acre Solds)
  - SOP Comp Results
  - Andrew's Strategy Notes (READ-ONLY)
"""

import os
from typing import Optional, List, Dict, Any, Tuple
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill, Alignment, numbers


# ──────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────────────────────────────────────

DEFAULT_WORKBOOK_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'data',
    'Land_Subdivision_Opportunities.xlsx'
)

TAB_ACTIVE_LISTINGS = "Active Listings"
TAB_HOT_LEADS = "HOT LEADS - Call Today"
TAB_MARKET_COMPS = "Market Comps (2-5 Acre Solds)"
TAB_SOP_COMP_RESULTS = "SOP Comp Results"
TAB_STRATEGY_NOTES = "Andrew's Strategy Notes"

READ_ONLY_TABS = [TAB_STRATEGY_NOTES]

ALL_TABS = [
    TAB_ACTIVE_LISTINGS,
    TAB_HOT_LEADS,
    TAB_MARKET_COMPS,
    TAB_SOP_COMP_RESULTS,
    TAB_STRATEGY_NOTES,
]


# ──────────────────────────────────────────────────────────────────────────────
# EXCEL CLIENT CLASS
# ──────────────────────────────────────────────────────────────────────────────

class ExcelClient:
    """
    openpyxl wrapper for the Land_Subdivision_Opportunities workbook.
    Provides typed access to all tabs with read/write operations.
    """

    def __init__(self, workbook_path: Optional[str] = None):
        """
        Initialize the Excel client.

        Args:
            workbook_path: Path to the .xlsx file. Defaults to data/Land_Subdivision_Opportunities.xlsx
        """
        self.workbook_path = workbook_path or DEFAULT_WORKBOOK_PATH
        self._wb = None
        self._headers_cache = {}

    def _ensure_loaded(self):
        """Load the workbook if not already loaded."""
        if self._wb is None:
            if not os.path.exists(self.workbook_path):
                raise FileNotFoundError(f"Workbook not found: {self.workbook_path}")
            self._wb = load_workbook(self.workbook_path)
            self._headers_cache = {}

    def _get_sheet(self, tab_name: str):
        """Get a worksheet by tab name."""
        self._ensure_loaded()
        if tab_name not in self._wb.sheetnames:
            raise ValueError(
                f"Tab '{tab_name}' not found. Available tabs: {self._wb.sheetnames}"
            )
        return self._wb[tab_name]

    def _check_writable(self, tab_name: str):
        """Raise error if tab is read-only."""
        if tab_name in READ_ONLY_TABS:
            raise PermissionError(
                f"Tab '{tab_name}' is READ-ONLY. Cannot write to Andrew's Strategy Notes."
            )

    def _get_headers(self, tab_name: str) -> Dict[str, int]:
        """
        Get header name → column index mapping for a tab.
        Caches results for performance.
        """
        if tab_name in self._headers_cache:
            return self._headers_cache[tab_name]

        ws = self._get_sheet(tab_name)
        headers = {}
        for cell in ws[1]:
            if cell.value is not None:
                headers[str(cell.value).strip()] = cell.column
        self._headers_cache[tab_name] = headers
        return headers

    def reload(self):
        """Force reload the workbook from disk."""
        self._wb = None
        self._headers_cache = {}
        self._ensure_loaded()

    def save(self):
        """Save the workbook to disk."""
        if self._wb:
            self._wb.save(self.workbook_path)

    def close(self):
        """Close the workbook."""
        if self._wb:
            self._wb.close()
            self._wb = None
            self._headers_cache = {}

    # ──────────────────────────────────────────────────────────────────────────
    # READ OPERATIONS
    # ──────────────────────────────────────────────────────────────────────────

    def get_tab_names(self) -> List[str]:
        """Return list of all tab/sheet names in the workbook."""
        self._ensure_loaded()
        return self._wb.sheetnames

    def get_headers(self, tab_name: str) -> List[str]:
        """Return list of column header names for a tab."""
        headers = self._get_headers(tab_name)
        return sorted(headers.keys(), key=lambda k: headers[k])

    def get_row_count(self, tab_name: str) -> int:
        """Return number of data rows (excluding header) in a tab."""
        ws = self._get_sheet(tab_name)
        return ws.max_row - 1 if ws.max_row > 1 else 0

    def get_all_rows(self, tab_name: str) -> List[Dict[str, Any]]:
        """
        Read all data rows from a tab as list of dicts.
        Keys are column header names.
        """
        ws = self._get_sheet(tab_name)
        headers = self._get_headers(tab_name)
        header_by_col = {v: k for k, v in headers.items()}

        rows = []
        for row_idx in range(2, ws.max_row + 1):
            row_data = {}
            is_empty = True
            for col_idx, header_name in header_by_col.items():
                cell = ws.cell(row=row_idx, column=col_idx)
                value = cell.value
                if value is not None:
                    is_empty = False
                row_data[header_name] = value
            row_data['_row_number'] = row_idx
            if not is_empty:
                rows.append(row_data)

        return rows

    def get_row(self, tab_name: str, row_number: int) -> Optional[Dict[str, Any]]:
        """
        Read a single row by row number (1-based, row 1 = header).
        Row 2 is the first data row.
        """
        ws = self._get_sheet(tab_name)
        if row_number < 2 or row_number > ws.max_row:
            return None

        headers = self._get_headers(tab_name)
        header_by_col = {v: k for k, v in headers.items()}

        row_data = {}
        for col_idx, header_name in header_by_col.items():
            cell = ws.cell(row=row_number, column=col_idx)
            row_data[header_name] = cell.value
        row_data['_row_number'] = row_number

        return row_data

    def find_rows(self, tab_name: str, column: str, value: Any) -> List[Dict[str, Any]]:
        """
        Find all rows where the given column matches the value.
        Case-insensitive string comparison for strings.
        """
        all_rows = self.get_all_rows(tab_name)
        results = []

        for row in all_rows:
            cell_val = row.get(column)
            if cell_val is None:
                continue

            if isinstance(value, str) and isinstance(cell_val, str):
                if cell_val.strip().lower() == value.strip().lower():
                    results.append(row)
            elif cell_val == value:
                results.append(row)

        return results

    def search_rows(self, tab_name: str, column: str, search_term: str) -> List[Dict[str, Any]]:
        """
        Search for rows where column contains the search term (case-insensitive).
        """
        all_rows = self.get_all_rows(tab_name)
        results = []
        term_lower = search_term.lower()

        for row in all_rows:
            cell_val = row.get(column)
            if cell_val is not None and term_lower in str(cell_val).lower():
                results.append(row)

        return results

    def get_column_values(self, tab_name: str, column: str) -> List[Any]:
        """Get all values from a specific column (excluding header)."""
        headers = self._get_headers(tab_name)
        if column not in headers:
            raise ValueError(f"Column '{column}' not found in tab '{tab_name}'")

        ws = self._get_sheet(tab_name)
        col_idx = headers[column]
        values = []

        for row_idx in range(2, ws.max_row + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            if cell.value is not None:
                values.append(cell.value)

        return values

    def get_unique_values(self, tab_name: str, column: str) -> List[Any]:
        """Get sorted unique values from a column."""
        values = self.get_column_values(tab_name, column)
        try:
            return sorted(set(values))
        except TypeError:
            return list(set(values))

    # ──────────────────────────────────────────────────────────────────────────
    # WRITE OPERATIONS
    # ──────────────────────────────────────────────────────────────────────────

    def update_cell(self, tab_name: str, row_number: int, column: str, value: Any):
        """
        Update a single cell value.

        Args:
            tab_name: Tab name (must not be read-only)
            row_number: Row number (1-based, row 2 = first data row)
            column: Column header name
            value: New value
        """
        self._check_writable(tab_name)
        headers = self._get_headers(tab_name)
        if column not in headers:
            raise ValueError(f"Column '{column}' not found in tab '{tab_name}'")

        ws = self._get_sheet(tab_name)
        col_idx = headers[column]
        ws.cell(row=row_number, column=col_idx).value = value

    def update_row(self, tab_name: str, row_number: int, data: Dict[str, Any]):
        """
        Update multiple cells in a row.

        Args:
            tab_name: Tab name (must not be read-only)
            row_number: Row number (1-based)
            data: Dict of column_name → value pairs
        """
        self._check_writable(tab_name)
        headers = self._get_headers(tab_name)
        ws = self._get_sheet(tab_name)

        for column, value in data.items():
            if column.startswith('_'):
                continue
            if column not in headers:
                continue
            col_idx = headers[column]
            ws.cell(row=row_number, column=col_idx).value = value

    def append_row(self, tab_name: str, data: Dict[str, Any]) -> int:
        """
        Append a new row at the bottom of the tab.

        Args:
            tab_name: Tab name (must not be read-only)
            data: Dict of column_name → value pairs

        Returns:
            The row number of the new row.
        """
        self._check_writable(tab_name)
        headers = self._get_headers(tab_name)
        ws = self._get_sheet(tab_name)
        new_row = ws.max_row + 1

        for column, value in data.items():
            if column.startswith('_'):
                continue
            if column not in headers:
                continue
            col_idx = headers[column]
            ws.cell(row=new_row, column=col_idx).value = value

        return new_row

    def delete_row(self, tab_name: str, row_number: int):
        """
        Delete a row by number.

        Args:
            tab_name: Tab name (must not be read-only)
            row_number: Row number to delete (must be >= 2, cannot delete header)
        """
        self._check_writable(tab_name)
        if row_number < 2:
            raise ValueError("Cannot delete header row (row 1)")

        ws = self._get_sheet(tab_name)
        ws.delete_rows(row_number)
        # Invalidate header cache since row indices may have shifted
        self._headers_cache.pop(tab_name, None)

    # ──────────────────────────────────────────────────────────────────────────
    # TAB-SPECIFIC CONVENIENCE METHODS
    # ──────────────────────────────────────────────────────────────────────────

    def get_active_listings(self) -> List[Dict[str, Any]]:
        """Get all rows from Active Listings tab."""
        return self.get_all_rows(TAB_ACTIVE_LISTINGS)

    def get_hot_leads(self) -> List[Dict[str, Any]]:
        """Get all rows from HOT LEADS - Call Today tab."""
        return self.get_all_rows(TAB_HOT_LEADS)

    def get_market_comps(self) -> List[Dict[str, Any]]:
        """Get all rows from Market Comps (2-5 Acre Solds) tab."""
        return self.get_all_rows(TAB_MARKET_COMPS)

    def get_sop_comp_results(self) -> List[Dict[str, Any]]:
        """Get all rows from SOP Comp Results tab."""
        return self.get_all_rows(TAB_SOP_COMP_RESULTS)

    def get_strategy_notes(self) -> List[Dict[str, Any]]:
        """Get all rows from Andrew's Strategy Notes tab (read-only)."""
        return self.get_all_rows(TAB_STRATEGY_NOTES)

    def add_active_listing(self, data: Dict[str, Any]) -> int:
        """Add a new row to Active Listings. Returns row number."""
        return self.append_row(TAB_ACTIVE_LISTINGS, data)

    def add_hot_lead(self, data: Dict[str, Any]) -> int:
        """Add a new row to HOT LEADS. Returns row number."""
        return self.append_row(TAB_HOT_LEADS, data)

    def add_market_comp(self, data: Dict[str, Any]) -> int:
        """Add a new row to Market Comps. Returns row number."""
        return self.append_row(TAB_MARKET_COMPS, data)

    def add_sop_comp_result(self, data: Dict[str, Any]) -> int:
        """Add a new row to SOP Comp Results. Returns row number."""
        return self.append_row(TAB_SOP_COMP_RESULTS, data)

    # ──────────────────────────────────────────────────────────────────────────
    # FORMATTING
    # ──────────────────────────────────────────────────────────────────────────

    def format_currency_column(self, tab_name: str, column: str):
        """Apply currency formatting ($#,##0.00) to a column."""
        self._check_writable(tab_name)
        headers = self._get_headers(tab_name)
        if column not in headers:
            return

        ws = self._get_sheet(tab_name)
        col_idx = headers[column]

        for row_idx in range(2, ws.max_row + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            if cell.value is not None:
                cell.number_format = '$#,##0.00'

    def format_header_row(self, tab_name: str):
        """Apply bold, blue background formatting to header row."""
        self._check_writable(tab_name)
        ws = self._get_sheet(tab_name)

        header_fill = PatternFill(start_color="4682B4", end_color="4682B4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=10)
        header_align = Alignment(horizontal="center", vertical="center")

        for cell in ws[1]:
            if cell.value is not None:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_align

    def auto_width_columns(self, tab_name: str):
        """Auto-adjust column widths based on content."""
        self._check_writable(tab_name)
        ws = self._get_sheet(tab_name)

        for col_cells in ws.columns:
            max_length = 0
            col_letter = get_column_letter(col_cells[0].column)

            for cell in col_cells:
                if cell.value is not None:
                    cell_len = len(str(cell.value))
                    max_length = max(max_length, cell_len)

            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[col_letter].width = adjusted_width

    # ──────────────────────────────────────────────────────────────────────────
    # SUMMARY / STATS
    # ──────────────────────────────────────────────────────────────────────────

    def get_tab_summary(self, tab_name: str) -> Dict[str, Any]:
        """Get a summary of a tab: row count, column count, headers."""
        ws = self._get_sheet(tab_name)
        headers = self.get_headers(tab_name)
        return {
            'tab_name': tab_name,
            'row_count': ws.max_row - 1 if ws.max_row > 1 else 0,
            'column_count': len(headers),
            'headers': headers,
            'is_read_only': tab_name in READ_ONLY_TABS,
        }

    def get_workbook_summary(self) -> Dict[str, Any]:
        """Get a summary of the entire workbook."""
        self._ensure_loaded()
        tabs = {}
        for tab_name in self._wb.sheetnames:
            tabs[tab_name] = self.get_tab_summary(tab_name)
        return {
            'workbook_path': self.workbook_path,
            'tab_count': len(tabs),
            'tabs': tabs,
        }


# ──────────────────────────────────────────────────────────────────────────────
# MODULE-LEVEL CONVENIENCE
# ──────────────────────────────────────────────────────────────────────────────

def get_client(workbook_path: Optional[str] = None) -> ExcelClient:
    """Get an ExcelClient instance."""
    return ExcelClient(workbook_path)


if __name__ == '__main__':
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_WORKBOOK_PATH

    if not os.path.exists(path):
        print(f"Workbook not found: {path}")
        print("Specify path as argument: python excel_client.py /path/to/workbook.xlsx")
        sys.exit(1)

    client = ExcelClient(path)
    summary = client.get_workbook_summary()

    print(f"\nWorkbook: {summary['workbook_path']}")
    print(f"Tabs: {summary['tab_count']}\n")

    for tab_name, info in summary['tabs'].items():
        ro = " [READ-ONLY]" if info['is_read_only'] else ""
        print(f"  {tab_name}{ro}: {info['row_count']} rows, {info['column_count']} columns")
        print(f"    Headers: {', '.join(info['headers'][:5])}{'...' if len(info['headers']) > 5 else ''}")

    client.close()
