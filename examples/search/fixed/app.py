import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--ignore-case', action='store_true')
parser.add_argument('--query', default='blue')
parser.add_argument('--limit', type=int, default=5)
args = parser.parse_args()
query = args.query.lower() if args.ignore_case else args.query
print('found' if query in ['blue', 'green'][:args.limit] else 'missing')
