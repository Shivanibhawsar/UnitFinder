from collections import Counter
from datetime import datetime
import logging
import pandas as pd
from pymongo import MongoClient

from entities.Activity import Model


class ModelDBController:
    def __init__(self, db_name='UnitFinder', collection_name='unit-finder'):
        # Initialize MongoDB client
        self.client = MongoClient('mongodb://localhost:27017/')
        self.db = self.client[db_name]
        self.collection = self.db[collection_name]

    # Insert a model into MongoDB
    def insert_model(self, model):
        if isinstance(model, Model):
            self.collection.insert_one(model.to_dict())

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

    def update_runs(self, user_id):
        """Updates the run history of a given user in MongoDB."""
        user_data = self.collection.find_one({"user_id": user_id})
        timestamp = datetime.now().isoformat()
        logging.info(f"Received user data: {user_data}")
        print (user_data)
        if not user_data:
            # User does not exist, create a new entry
            data = {
                "user_id": user_id,
                "exports": [],
                "runs": [
                    {
                        "run_id": 1,  # First run
                        "timestamp": timestamp
                    }
                ]
            }
            self.insert_model(Model(user_id=user_id, exports=[], runs=[{"run_id": 1, "timestamp": timestamp}]))
        else:
            # User exists, append a new run entry
            new_run = {
                "run_id": len(user_data["runs"]) + 1,
                "timestamp": timestamp
            }
            self.collection.update_one(
                {"user_id": user_id},
                {"$push": {"runs": new_run}}
            )

        print(f"Updated runs for user {user_id}")

    # Update the exports for a specific user and plan
    def update_exports(self, user_id, plan_id):
        """Updates the exports list for a user in MongoDB."""
        timestamp = datetime.now().isoformat()

        # Check if user exists
        user_data = self.collection.find_one({"user_id": user_id})

        if not user_data:
            # User does not exist, create a new entry
            data = {
                "user_id": user_id,
                "exports": [
                    {
                        "plan_id": plan_id,
                        "timestamp": timestamp
                    }
                ],
                "runs": []
            }
            self.insert_model(Model(user_id=user_id, exports=[{"plan_id": plan_id, "timestamp": timestamp}], runs=[]))
        else:
            # User exists, append new export entry
            new_export = {
                "plan_id": plan_id,
                "timestamp": timestamp
            }
            self.collection.update_one(
                {"user_id": user_id},
                {"$push": {"exports": new_export}}
            )

        print(f"Updated exports for user {user_id} with plan {plan_id}")

    def get_data(self):
        """Retrieves all user export and run data from MongoDB."""

        user_data = list(self.collection.find({}))  # Retrieve all documents
        exports_data = []
        runs_data = []
        all_timestamps = []

        for data in user_data:
            exports_data.extend(data.get("exports", []))
            runs = data.get("runs", [])
            runs_data.append(runs)

            for run in runs:
                all_timestamps.append(run["timestamp"])

        # Convert timestamps to dates for counting occurrences
        dates = [datetime.fromisoformat(ts).date() for ts in all_timestamps]
        date_counts = Counter(dates)

        # Sort dates and counts
        sorted_dates = sorted(date_counts.keys())
        sorted_counts = [date_counts[date] for date in sorted_dates]

        return sorted_dates, sorted_counts

