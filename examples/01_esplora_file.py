"""Elenca alberi, gruppi, branch e oggetti di un file ROOT.

Esecuzione:
    python examples/01_esplora_file.py /percorso/Processed_run.root
"""

import argparse
import octoananas as oa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="File ROOT da esplorare")
    args = parser.parse_args()

    with oa.open(args.file) as root:
        print(root.summary())
        print("\nTTree:")
        print(root.trees().to_string(index=False))
        print("\nIstogrammi:")
        print(root.objects(kind="hist1d").to_string(index=False))
        print(root.objects(kind="hist2d").to_string(index=False))
        print("\nBranch del gruppo principale:")
        print(root.branches(entries=root.dataset().entries).to_string(index=False))


if __name__ == "__main__":
    main()
