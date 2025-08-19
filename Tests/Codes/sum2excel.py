import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, Border, Side, Alignment

def to_excel_with_format(df, filename, title=None):
   """
   Export DataFrame to Excel with academic three-line table formatting.
   
   Parameters:
   -----------
   df : pandas.DataFrame
       The DataFrame to export
   filename : str
       Output Excel filename
   title : str, optional
       Table title to display above the data
   """
   # Export DataFrame to Excel without formatting (basic export first)
   df.to_excel(filename, index=True)

   # Open the exported Excel file for style processing
   wb = load_workbook(filename)
   ws = wb.active

   # Define font and border settings
   font = Font(name='Times New Roman', size=9.5)
   thin = Side(border_style="thin", color="000000")

   # Determine table boundaries
   header_row = 1
   data_start_row = header_row + 1
   data_end_row = ws.max_row
   data_start_col = 1
   data_end_col = ws.max_column

   # If title is provided, insert a row above the data for the title
   if title:
       ws.insert_rows(1)
       title_cell = ws.cell(row=1, column=1)
       title_cell.value = title
       title_cell.font = Font(name='Times New Roman', size=9.5, bold=True)
       ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=data_end_col)
       title_cell.alignment = Alignment(horizontal='center', vertical='center')
       # After title insertion, shift header and data rows down
       header_row += 1
       data_start_row += 1
       data_end_row += 1

   # Apply formatting and numerical processing to cells
   for r in range(1, ws.max_row + 1):
       for c in range(1, ws.max_column + 1):
           cell = ws.cell(row=r, column=c)
           # Set font and alignment
           cell.font = font
           cell.alignment = Alignment(horizontal='center', vertical='center')

           # Format numbers in data area to 4 decimal places
           # Data area spans from data_start_row to data_end_row
           # First column is index (variable names), no number formatting needed
           # Other columns are data columns
           if (data_start_row <= r <= data_end_row) and (c > 1):
               # Format numeric values to 4 decimal places
               val = cell.value
               if isinstance(val, (int, float)):
                   cell.value = float(f"{val:.4f}")

   # Add three-line table horizontal borders
   # 1. Top border above header row
   for c in range(data_start_col, data_end_col + 1):
       cell = ws.cell(row=header_row, column=c)
       cell.border = Border(top=thin)

   # 2. Bottom border of header row (line below header)
   for c in range(data_start_col, data_end_col + 1):
       cell = ws.cell(row=header_row, column=c)
       # Preserve existing top border, add bottom border
       cell.border = Border(top=cell.border.top, bottom=thin)

   # 3. Bottom border of table (below last data row)
   for c in range(data_start_col, data_end_col + 1):
       cell = ws.cell(row=data_end_row, column=c)
       cell.border = Border(bottom=thin, top=cell.border.top, left=cell.border.left, right=cell.border.right)

   # Save the formatted workbook
   wb.save(filename)
   print(f"Table successfully exported to '{filename}' with formatting applied.")
