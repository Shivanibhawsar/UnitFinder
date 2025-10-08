import logging
from datetime import datetime

from controllers.ModelController import ModelDBController
from entities.Activity import DailyRunStats
from entities.RevitTools import UserClick, ToolUsage
from datetime import datetime
import logging
from controllers.ModelController import ModelDBController
from datetime import datetime

def update_runs(user_id):
    """Updates the run history of a given user in MongoDB."""
    logging.info(f"Received user data: {user_id}")
    model_controller = ModelDBController()
    model_controller.update_runs(user_id=user_id)


def update_exports(user_id, plan_id):
    """Updates the exports list for a user in MongoDB."""
    model_controller = ModelDBController()
    model_controller.update_exports(user_id=user_id, plan_id=plan_id)



def update_run_stats(collection, project=None, state=None, br_number=None, type=None,
                     bathroom_number=None, rating=None, tag=None, area=None):
    """
    Updates daily run statistics in MongoDB.
    Aggregates clicks by date and filters: project, state, bedroom, type, bathroom, rating, tag, area range.
    """

    def update_stat_list(key: str, value):
        """Helper to update or insert a record into the list for a given key."""
        updated = False
        for record in doc.get(key, []):
            if record.get("value") == value:
                record["clicks"] += 1
                updated = True
                break
        if not updated:
            doc.setdefault(key, []).append({"value": value, "clicks": 1, "date": datetime.utcnow()})
        updates[key] = doc[key]

    try:
        today = datetime.utcnow().strftime("%Y-%m-%d")
        doc = collection.find_one({"date": today})

        # --- Normalize area to range buckets ---
        area_bucket = None
        if area is not None:
            # define 500-unit buckets (0-500, 500-1000, ...)
            bucket_start = (area // 500) * 500
            bucket_end = bucket_start + 500
            area_bucket = f"{bucket_start}-{bucket_end}"

        if not doc:
            # Create new document for today
            new_doc = DailyRunStats(date=today, clicks=1).dict()

            if project:
                new_doc["project_stats"] = [{"value": project, "clicks": 1, "date": datetime.utcnow()}]
            if state:
                new_doc["state_stats"] = [{"value": state, "clicks": 1, "date": datetime.utcnow()}]
            if br_number:
                new_doc["bedroom_stats"] = [{"value": br_number, "clicks": 1, "date": datetime.utcnow()}]
            if type:
                new_doc["type_stats"] = [{"value": type, "clicks": 1, "date": datetime.utcnow()}]
            if bathroom_number:
                new_doc["bathroom_stats"] = [{"value": bathroom_number, "clicks": 1, "date": datetime.utcnow()}]
            if rating:
                new_doc["rating_stats"] = [{"value": rating, "clicks": 1, "date": datetime.utcnow()}]
            if tag:
                new_doc["tag_stats"] = [{"value": tag, "clicks": 1, "date": datetime.utcnow()}]
            if area_bucket:
                new_doc["area_stats"] = [{"value": area_bucket, "clicks": 1, "date": datetime.utcnow()}]

            collection.insert_one(new_doc)
            return {"status": "created", "date": today}

        # --- If document exists, update it ---
        clicks = doc.get("clicks", 0) + 1
        updates = {"clicks": clicks}

        if project:
            update_stat_list("project_stats", project)
        if state:
            update_stat_list("state_stats", state)
        if br_number:
            update_stat_list("bedroom_stats", br_number)
        if type:
            update_stat_list("type_stats", type)
        if bathroom_number:
            update_stat_list("bathroom_stats", bathroom_number)
        if rating:
            update_stat_list("rating_stats", rating)
        if tag:
            update_stat_list("tag_stats", tag)
        if area_bucket:
            update_stat_list("area_stats", area_bucket)

        collection.update_one({"date": today}, {"$set": updates})
        return {"status": "updated", "date": today, "clicks": clicks}

    except Exception as e:
        return {"status": "error", "message": str(e)}

