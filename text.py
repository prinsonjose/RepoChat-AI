# test.py

from services.embeddings import (
    build_index,
    search
)

text = """
FILE: auth.py

def login():
    pass

FILE: payment.py

def process_payment():
    pass
"""

build_index(text)

print(
    search(
        "payment"
    )
)