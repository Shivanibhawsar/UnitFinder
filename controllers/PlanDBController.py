from collections import Counter
from datetime import datetime
import logging
import pandas as pd
from bson import ObjectId
from pymongo import MongoClient

from entities.Activity import Model
from entities.PlanRepository import PlanRepository


class PlanDBController:
    def __init__(self, db_name='UnitFinder', collection_name='PlanRepository'):
        # Initialize MongoDB client
        self.client = MongoClient('mongodb://localhost:27017/')
        self.db = self.client[db_name]
        self.collection = self.db[collection_name]

    # Insert a model into MongoDB
    def insert_model(self, model):
        if isinstance(model, PlanRepository):
            self.collection.insert_one(model.to_dict())

    def update_model(self, model, plan_id):
        doc = model.dict(exclude_unset=True)

        self.collection.update_one(
            {"_id": str(plan_id)},  # Filter by _id (proposal_id)
            {"$set": doc},  # Set new values
            upsert=True  # Insert if not found
        )

    # Retrieve all models from MongoDB
    def get_all_models(self):
        models = self.collection.find()
        return [model for model in models]

    # Retrieve a model by ID
    def get_model_by_id(self, model_id):
        return self.collection.find_one({"model_id": model_id})

    # Close MongoDB connection
    def close_connection(self):
        self.client.close()

    def get_data(self):
        plan_data_cursor = self.collection.find()
        return pd.DataFrame(list(plan_data_cursor))

