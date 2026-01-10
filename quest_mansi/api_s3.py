import json
import requests
import boto3

BUCKET = "rearc-quest-mansi"
DATAUSA_URL = "https://honolulu-api.datausa.io/tesseract/data.jsonrecords?cube=acs_yg_total_population_1&drilldowns=Year%2CNation&locale=en&measures=Population"
S3_KEY = "api/population.json" 

s3 = boto3.client("s3")


def fetch_population_to_s3(bucket: str, s3_key: str) -> dict:
# call the API
    api_resp = requests.get(DATAUSA_URL)
    api_resp.raise_for_status()

    print("API call successful")

# upload response JSON to S3
    print("Uploading JSON to S3...")

    s3.put_object(
        Bucket=BUCKET,
        Key=S3_KEY,
        Body=json.dumps(api_resp.json()),
        ContentType="application/json"
    )

    print("Upload complete")
    return {"saved_to": f"s3://{bucket}/{s3_key}"}

