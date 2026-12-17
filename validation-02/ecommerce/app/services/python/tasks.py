import json


def compute(data, args):
    order = json.loads(data)
    total = sum(row['cents'] for row in order['lines'])
    receipt = [f"Order {order['id']}"] + [
        f"{row['qty']} x {row['name']}  {row['cents']} cents" for row in order['lines']]
    receipt.append(f"Total EUR {total//100}.{total%100:02d}")
    return dict(total=total), '\n'.join(receipt).encode(), 'receipt.txt', 'text/plain'
