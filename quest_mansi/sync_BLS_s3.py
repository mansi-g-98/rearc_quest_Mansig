import hashlib
import re
import urllib
import requests
import boto3

s3 = boto3.client("s3")#for s3 boto function
pattern = re.compile(r'href="([^"]+)"', re.IGNORECASE) #regex for reading html file names
#debug showed it was reading only lowercase

#Config Setup:
BUCKET="rearc-quest-mansi"
S3_PREFIX = "bls/pr/"
BLS_URL = "https://download.bls.gov/pub/time.series/pr/"
USER_AGENT = "Mansi Gangakhedkar (mgangakhedkar.02@gmail.com)"

#  Get list of files from BLS website

def get_bls_files():
    response = requests.get(
        BLS_URL,
        headers={"User-Agent": USER_AGENT},
        timeout=30
    )
    response.raise_for_status()

    # print("DEBUG: first 500 chars of response:")
    # print(response.text[:500])


    links = pattern.findall(response.text)

    # Keep only files (ignore folders and query links)
    return sorted(
    f.split("/")[-1] for f in links
    if not f.endswith("/") and not f.startswith("?") and not f.startswith("#")
    )



# Get list of files already exist in S3

def get_s3_files():
    response = s3.list_objects_v2(
        Bucket=BUCKET,
        Prefix=S3_PREFIX
    )

    if "Contents" not in response:
        return {}

    # checking size of file
    return {
        obj["Key"].replace(S3_PREFIX, ""): obj["Size"]
        for obj in response["Contents"]
    }



#Upload file only if new or changed

def updated_files(filename, s3_files):
    file_url = BLS_URL + filename

    response = requests.get(
        file_url,
        headers={"User-Agent": USER_AGENT},
        timeout=60
    )
    response.raise_for_status()

    content = response.content
    file_size = len(content)

    # Skip upload if file exists and size is same
    if filename in s3_files and s3_files[filename] == file_size:
        return False

    s3.put_object(
        Bucket=BUCKET,
        Key=S3_PREFIX + filename,
        Body=content,
        ContentType="text/plain"
    )
    return True



#Delete files removed from BLS

def delete_removed(bls_files, s3_files):
    for filename in s3_files:
        if filename not in bls_files:
            s3.delete_object(
                Bucket=BUCKET,
                Key=S3_PREFIX + filename
            )



# MAIN EXECUTION

def sync_bls_to_s3(bucket: str, s3_prefix: str, user_agent: str) -> dict:
    print("Starting BLS to S3 Sync")

    bls_files = get_bls_files()
    s3_files = get_s3_files()

    uploaded = 0
    skipped = 0

    for filename in bls_files:
        if updated_files(filename, s3_files):
            uploaded += 1
        else:
            skipped += 1

    delete_removed(bls_files, s3_files)

    print("SYNC IS COMPLETED")
    print(f"Files found on BLS : {len(bls_files)}")
    print(f"Uploaded (new/changed): {uploaded}")
    print(f"Skipped (unchanged): {skipped}")
    print(f"S3 Location: s3://{BUCKET}/{S3_PREFIX}")


    return {
        "found": len(bls_files),
        "uploaded": uploaded,
        "skipped": skipped,
        "s3_location": f"s3://{bucket}/{s3_prefix}"
    }


# if __name__ == "__main__":
#     main()