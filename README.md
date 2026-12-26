# csvdoctor

Find out why a CSV file will not import, and write a clean copy. One Python file, no dependencies.

*CSV fayl nega ochilmayotganini aniqlaydi va tozalangan nusxasini yaratadi.*

## Usage

Requires Python 3.10 or newer.

```sh
python csvdoctor.py customers.csv
python csvdoctor.py customers.csv --fix clean.csv
python csvdoctor.py old.csv --encoding cp1251 --fix clean.csv
```

Example output:

```
customers.csv: 6 rows, semicolon-separated, utf-8
  row 1: column name 'phone' appears 2 times
  row 4: blank row
  row 5: 2 columns, header has 4
3 issue(s)
```

It detects comma, semicolon, tab and pipe separators, and reports unnamed or repeated columns, rows with the wrong number of columns, blank rows, duplicate rows and stray spaces. The exit code is 1 when there are issues.

`--fix` writes comma-separated UTF-8, trims values and removes blank rows. It never overwrites a file, and it keeps duplicate and uneven rows, because only you can decide what they should be.

## Known limits

- The first non-empty row is treated as the header.
- Row numbers count records, so they differ from line numbers when values contain line breaks.
- The whole file is loaded into memory.

## License

MIT
