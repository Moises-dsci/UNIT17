"""Extract model columns from local CICIDS2017 labelled-flow CSVs or a ZIP."""
import argparse
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

COLUMNS = [
    "Label", "Flow Duration", "Total Fwd Packets", "Flow Bytes/s",
    "Bwd Packet Length Std", "Flow Packets/s",
]


def ingest(source, filename):
    table = pd.read_csv(
        source, encoding="latin-1", usecols=lambda col: col.strip() in COLUMNS,
        low_memory=False,
    )
    table.columns = table.columns.str.strip()
    missing = set(COLUMNS) - set(table.columns)
    if missing:
        raise ValueError(f"{filename}: faltan columnas {sorted(missing)}")
    table.insert(0, "source_file", Path(filename).name)
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data/CICIDS2017.csv.gz"))
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.source.suffix.lower() == ".zip":
        with ZipFile(args.source) as archive:
            names = sorted(
                name for name in archive.namelist()
                if name.lower().endswith(".csv") and not Path(name).name.startswith("._")
            )
            if not names:
                parser.error("El ZIP no contiene CSV de flujos")
            for index, name in enumerate(names):
                with archive.open(name) as stream:
                    ingest(stream, name).to_csv(
                        args.out, mode="a" if index else "w", header=index == 0, index=False,
                    )
                print(name, flush=True)
    else:
        ingest(args.source, args.source.name).to_csv(args.out, index=False)


if __name__ == "__main__":
    main()
