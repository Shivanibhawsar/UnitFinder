


def update_rating(collection, plan_id: int, rating: float):
    if not plan_id or not rating:
        return
    if type(plan_id) is int:
        plan_id = str(plan_id)
    plan = collection.find_one({"_id": plan_id})
    if not plan:
        return

    prev_count = plan.get("rating_count", 0)
    prev_avg = plan.get("rating", 0)

    updated_count = prev_count + 1
    updated_avg = (prev_avg * prev_count + rating) / updated_count

    collection.update_one(
        {"_id": str(plan_id)},
        {"$set": {
            "rating": round(updated_avg, 2),
            "rating_count": updated_count
        }}
    )


def update_tags(collection, plan_id: int, tag_val: str):
    if not plan_id or not tag_val:
        return
    if type(plan_id) is int:
        plan_id = str(plan_id)
    plan = collection.find_one({"_id": plan_id})
    if not plan:
        return

    current_tags = plan.get("tags", [])
    if tag_val not in current_tags:
        current_tags.append(tag_val)

        collection.update_one(
            {"_id": str(plan_id)},
            {"$set": {"tags": current_tags}}
        )



