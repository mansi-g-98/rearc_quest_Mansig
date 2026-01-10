import os
from sync_BLS_s3 import sync_bls_to_s3
from api_s3 import fetch_population_to_s3

def handler(event, context):
    bucket = os.environ["BUCKET"]
    bls_prefix = os.environ.get("BLS_PREFIX", "bls/pr/")
    pop_key = os.environ.get("POP_KEY", "api/population.json")
    user_agent = os.environ.get("USER_AGENT", "Mansi Gangakhedkar (mgangakhedkar.02@gmail.com)")

    print("Running Part 1 -BLS sync")
    p1 = sync_bls_to_s3(bucket, bls_prefix, user_agent)
    print("Part 1 ", p1)

    print("Running Part 2 -Population API")
    p2 = fetch_population_to_s3(bucket, pop_key)
    print("Part 2 ", p2)

    return {"status": "ok", "part1": p1, "part2": p2}
