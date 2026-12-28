# Chart a sqlitefid database with Datasette

[Datasette](https://datasette.io/) lets you run SQL against a SQLite file in
your browser. [datasette-vega](https://github.com/simonw/datasette-vega)
adds charts to the query results.

## Open a local database

From the sqlitefid checkout, create a virtual environment and install the
tools together. These examples use Datasette 0.65.7 and datasette-vega 0.7.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install . datasette==0.65.7 datasette-vega==0.7
datasette plugins
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.
Check that the plugin list includes `datasette-vega`.

If you have a database already, skip the export step. Otherwise, put a
Siegfried YAML export named `scan.yaml` in the current directory and run
the following command in a directory without an existing `scan.db`.

```sh
sqlitefid --export scan.yaml
```

Start Datasette with the finished database. The immutable option assumes
the file will stay unchanged while Datasette is running.

```sh
datasette serve --immutable scan.db --host 127.0.0.1
```

Open <http://127.0.0.1:8001/scan> and run each query below in the SQL
editor. Substitute your database name if it differs. Keep the server local
because the database can include file paths and hashes. Stop it with Ctrl+C.

## Which extensions are most common?

```sql
SELECT coalesce(nullif(lower(trim(EXT)), ''), '(no extension)') AS extension,
       count(*) AS files
FROM FILEDATA
WHERE lower(TYPE) <> 'folder' OR TYPE IS NULL
GROUP BY 1
ORDER BY files DESC, extension
LIMIT 15;
```

Select **Show charting options** and choose a bar chart. Set X to
`extension` (ordinal) and Y to `files` (quantitative). This counts file
records, including containers, once each even if several tools identified
the same file.

## Which formats did PRONOM identify?

```sql
SELECT i.ID AS format_id, count(DISTINCT r.FILE_ID) AS files
FROM IDRESULTS AS r
JOIN IDDATA AS i ON i.ID_ID = r.ID_ID
JOIN NSDATA AS n ON n.NS_ID = i.NS_ID
WHERE lower(n.NS_NAME) = 'pronom'
  AND i.ID IS NOT NULL AND i.ID NOT IN ('', 'UNKNOWN')
GROUP BY i.ID
ORDER BY files DESC, format_id
LIMIT 15;
```

Choose a bar chart with `format_id` (ordinal) on X and `files`
(quantitative) on Y. A file with two distinct format IDs contributes to
both bars, so their sum can exceed the file count. If the query returns
no rows, run `SELECT NS_NAME FROM NSDATA;` and substitute a namespace
present in your export, using lowercase in the filter.
