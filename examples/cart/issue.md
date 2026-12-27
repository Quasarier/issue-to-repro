# Free shipping fails exactly at the threshold

With Python 3.12, python app.py --region US --subtotal 50 --currency USD prints 55. Orders of 50 or more ship free, so I expected 50. A subtotal of 51 prints 51.
