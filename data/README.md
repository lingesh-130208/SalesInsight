# Dataset guidance

SalesInsight intentionally does not bundle a third-party dataset whose redistribution terms have not been verified.

For a reproducible internship demonstration:
1. Obtain a retail sales CSV/XLSX from a source that permits your intended use.
2. Keep the source's original name, author, URL, licence and download date in your project notes.
3. Upload the file to the Streamlit app or the Google Colab notebook.
4. Record the source row count, date range, missing values and cleaning exclusions before interpreting results.

The app requires a date and sales/revenue column. Product, category, city, order ID and customer ID enrich the analysis but are optional. City/customer insights are omitted when those fields are absent.

Do not combine unrelated datasets merely to manufacture a city column or a larger sales total. Clearly label synthetic practice data as synthetic.
