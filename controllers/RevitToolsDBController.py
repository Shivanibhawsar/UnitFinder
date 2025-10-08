import logging
from datetime import datetime

from controllers.ModelController import ModelDBController
from entities.RevitTools import UserClick, ToolUsage, DailyUsage

def update_tool_runs(collection, tool_name, username):
    try:
        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        doc = collection.find_one({"tool": tool_name})

        if doc:
            user_found = False
            for record in doc.get("usage", []):
                if record["username"] == username:
                    user_found = True
                    # Look for today's usage
                    daily_found = False
                    for daily in record.get("daily_usage", []):
                        if daily["date"] == today_str:
                            daily["clicks"] += 1
                            daily_found = True
                            break
                    if not daily_found:
                        record.setdefault("daily_usage", []).append({
                            "date": today_str,
                            "clicks": 1
                        })
                    break

            if not user_found:
                doc["usage"].append({
                    "username": username,
                    "daily_usage": [
                        {"date": today_str, "clicks": 1}
                    ]
                })

            # Update document
            collection.update_one({"tool": tool_name}, {"$set": {"usage": doc["usage"]}})
            return {"status": "updated", "tool": tool_name, "username": username}

        else:
            # Create new tool document with proper structure
            new_tool = {
                "tool": tool_name,
                "usage": [
                    {
                        "username": username,
                        "daily_usage": [
                            {"date": today_str, "clicks": 1}
                        ]
                    }
                ]
            }
            collection.insert_one(new_tool)
            return {"status": "created", "tool": tool_name, "username": username}

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "tool": tool_name,
            "username": username
        }
