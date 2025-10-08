from flask import g
from pymongo import MongoClient
from tenacity import wait_exponential, stop_after_attempt, retry
from constants import *


@retry(wait=wait_exponential(multiplier=2, min=1, max=10), stop=stop_after_attempt(5))
def connectDB():
    if 'db' not in g:
        client = MongoClient(DB_URL)  # Update with your DB URL if needed
        g.db = client[DB_NAME]  # Replace with your database name
        return g.db






