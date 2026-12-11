import csv
import math
from collections import Counter
from decimal import Decimal
from itertools import islice


class CsvError(ValueError):
    pass


def number(value, delimiter):
    value = value.strip()
    if delimiter == ";" and "," in value and "." not in value:
        value = value.replace(",", ".")
    try:
        result = float(value)
    except ValueError:
        return None
    return result if math.isfinite(result) else None


def analyze_csv(file_path, selected):
    with file_path.open(encoding="utf-8-sig", newline="") as stream:
        sample = stream.read(8192)
        if "\0" in sample:
            raise CsvError("The file contains binary data.")
        stream.seek(0)
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
        except csv.Error:
            header = sample.partition("\n")[0]
            delimiter = max((",", ";", "\t"), key=header.count)

        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        headers = [value.strip() for value in next(reader, [])]
        if not headers or not any(headers):
            raise CsvError("The CSV needs a header row with column names.")
        if len(headers) > 100:
            raise CsvError("The CSV can contain up to 100 columns.")
        headers = [label[:120] or f"Column {index + 1}" for index, label in enumerate(headers)]

        numeric = [True] * len(headers)
        counts = [0] * len(headers)
        preview = []
        row_count = 0
        for row in reader:
            if not row:
                continue
            if len(row) != len(headers):
                raise CsvError(f"CSV line {reader.line_num} has a different number of fields than the header.")
            row_count += 1
            if len(preview) < 10:
                preview.append([value[:200] for value in row])
            for index, value in enumerate(row):
                if value.strip() and numeric[index]:
                    numeric[index] = number(value, delimiter) is not None
                    counts[index] += 1

        columns = [{"index": index, "label": headers[index]}
                   for index, valid in enumerate(numeric) if valid and counts[index]]
        if not columns:
            return headers, preview, row_count, columns, None

        active = next((column for column in columns if str(column["index"]) == selected), columns[0])
        stream.seek(0)
        rows = (row for row in islice(csv.reader(stream, delimiter=delimiter), 1, None) if row)
        values = [number(row[active["index"]], delimiter) for row in rows]
        return headers, preview, row_count, columns, summarize(values, active)


def summarize(values, active):
    present = [value for value in values if value is not None]
    low, high = min(present), max(present)
    scale = max(abs(low), abs(high), 1e-300)
    minimum, maximum = low / scale, high / scale
    span = maximum - minimum

    def position(value):
        return (value / scale - minimum) / span if span else 0.5

    bins = 8 if span else 1
    counts = Counter(min(bins - 1, int(position(value) * bins)) for value in present)
    stride = max(1, math.ceil(len(values) / 180))
    series = []
    for start in range(0, len(values), stride):
        group = [value for value in values[start:start + stride] if value is not None]
        if not group:
            series.append(None)
            continue
        center = math.fsum(position(value) for value in group) / len(group)
        series.append([start / max(1, len(values) - 1), center])

    mean = sum((Decimal.from_float(value) for value in present), Decimal(0)) / len(present)
    return {
        **active,
        "min": format(low, ".5g"),
        "max": format(high, ".5g"),
        "mean": format(mean, ".5g"),
        "series": series,
        "distribution": [
            {
                "count": counts[index],
                "label": format(low if not span else (minimum + span * index / bins) * scale, ".4g"),
            }
            for index in range(bins)
        ],
    }
