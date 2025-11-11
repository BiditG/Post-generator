import csv
import sys

src = 'train.converted.csv'
out = 'first_row.csv'

try:
    with open(src, newline='', encoding='utf-8') as fh:
        reader = list(csv.reader(fh))
        if len(reader) < 2:
            print('No data rows found in', src)
            sys.exit(1)
        header = reader[0]
        first = reader[1]
    with open(out, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerow(first)
    print('Wrote', out)
except FileNotFoundError:
    print('Source CSV not found:', src)
    sys.exit(1)
