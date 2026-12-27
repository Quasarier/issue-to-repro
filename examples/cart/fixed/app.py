import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--region', default='US')
parser.add_argument('--currency', default='USD')
parser.add_argument('--subtotal', type=int, default=0)
order = parser.parse_args()
print(order.subtotal if order.subtotal >= 50 else order.subtotal + 5)
