import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--label')
parser.add_argument('values', type=int, nargs='*')
values = parser.parse_args().values
print(sum(values) / len(values) if values else 0)
