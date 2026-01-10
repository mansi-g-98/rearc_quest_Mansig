# rearc_quest_Mansig

## Step 1 (BLS → S3 Sync)
## Source dataset
BLS PR time series directory:
https://download.bls.gov/pub/time.series/pr/

## Republished dataset location
s3://rearc-quest-mansi/bls/pr/

## What the script does
- Fetches the BLS directory listing and dynamically discovers all files (no hardcoded filenames)
- Adds a User-Agent header with contact info to comply with BLS programmatic access policy and avoid 403 blocks
- Uploads only new/changed files (skips unchanged files on repeated runs)
- Deletes objects from S3 if they are removed from the upstream BLS directory

## How to run
```bash
python sync_BLS_s3.py


# Step 2 – Fetch API Data and Save to S3

### Source API
This step fetches population data from the DataUSA public API:

https://honolulu-api.datausa.io/tesseract/data.jsonrecords?cube=acs_yg_total_population_1&drilldowns=Year%2CNation&locale=en&measures=Population

The API returns JSON data containing population counts by year and nation.

### What the script does
The script performs the following actions:

- Calls the DataUSA API using an HTTP GET request
- Checks that the API call was successful
- Saves the full JSON response as a file in Amazon S3
- Prints progress messages so it is easy to follow execution


### Output location in S3
The API response is saved as a JSON file at:
s3://rearc-quest-mansi/api/population.json

## How to run
```bash
python api_s3.py


# Step 3 - Analysis and Reports
Source datasets

This step uses the datasets generated in Steps 1 and 2:

BLS PR Time Series (cleaned)
s3://rearc-quest-mansi/bls/pr/pr.data.0.Current

Population API Data (cleaned)
s3://rearc-quest-mansi/api/population.json

Both datasets are loaded into Pandas DataFrames for analysis.

## Report 1 – US Population Statistics (2013–2018)

Objective
Compute the mean and standard deviation of the annual United States population for the years 2013 through 2018 (inclusive).

In the code 
Filters done on population data to years 2013–2018
and records where Nation = "United States"

Calculates:
Mean population
Standard deviation of population

Output Table:
	years	mean_population	stddev_population
0	2013-2018	322069808.0	4.158441e+06


## Report 2 – Best Year per BLS Series

Objective
For each series_id in the BLS time-series dataset, identify the year with the largest total quarterly value.

Filters BLS data to quarterly periods (Q01–Q04)
Groups data by series_id and year
Sums value across all quarters for each year
Selects the year with the maximum summed value for each series_id

Output Table:
	series_id	year	value
0	PRS30006011	2022	20.500
1	PRS30006012	2022	17.100
2	PRS30006013	1998	705.895
3	PRS30006021	2010	17.700
4	PRS30006022	2010	12.400
5	PRS30006023	2014	503.216


## Report 3 – Series Value with Population

Objective
Generate a report that shows the quarterly BLS value for:
series_id = PRS30006032
period = Q01
along with the population for the same year, if population data is available.


Filters BLS data to the specified series and period
Selects relevant columns
Merge a left join with the population dataset on year
Sorts the result by year

Output Table:
	series_id	year	period	value	Population
0	PRS30006032	1995	Q01	0.0	NaN
1	PRS30006032	1996	Q01	-4.2	NaN
2	PRS30006032	1997	Q01	2.8	NaN
3	PRS30006032	1998	Q01	0.9	NaN
4	PRS30006032	1999	Q01	-4.1	NaN
5	PRS30006032	2000	Q01	0.5	NaN
6	PRS30006032	2001	Q01	-6.3	NaN
7	PRS30006032	2002	Q01	-6.6	NaN
8	PRS30006032	2003	Q01	-5.7	NaN
9	PRS30006032	2004	Q01	2.0	NaN
10	PRS30006032	2005	Q01	-0.5	NaN
11	PRS30006032	2006	Q01	1.8	NaN
12	PRS30006032	2007	Q01	-0.8	NaN
13	PRS30006032	2008	Q01	-3.5	NaN
14	PRS30006032	2009	Q01	-21.0	NaN
15	PRS30006032	2010	Q01	3.2	NaN
16	PRS30006032	2011	Q01	1.5	NaN
17	PRS30006032	2012	Q01	2.5	NaN
18	PRS30006032	2013	Q01	0.5	316128839.0
19	PRS30006032	2014	Q01	-0.1	318857056.0
20	PRS30006032	2015	Q01	-1.7	321418821.0
21	PRS30006032	2016	Q01	-1.4	323127515.0
22	PRS30006032	2017	Q01	0.9	325719178.0
23	PRS30006032	2018	Q01	0.5	327167439.0
24	PRS30006032	2019	Q01	-1.6	328239523.0
25	PRS30006032	2020	Q01	-7.0	NaN
26	PRS30006032	2021	Q01	0.7	331893745.0
27	PRS30006032	2022	Q01	5.3	333287562.0
28	PRS30006032	2023	Q01	0.3	334914896.0
29	PRS30006032	2024	Q01	-0.7	NaN
30	PRS30006032	2025	Q01	0.4	NaN

Population is NaN for the years its not available


# Step-4 Automation

### Objective
This step automates the data ingestion and processing pipeline built in Steps 1–3 using AWS managed services. The goal is to run the ingestion daily and trigger downstream processing when new data arrives.

### Architecture Overview

The following AWS services are used:
AWS Lambda
Executes Part 1 (BLS → S3 sync) and Part 2 (Population API → S3)
Implemented as a lightweight wrapper that calls existing Python scripts

## Resources Created
### Lambda (Ingestion)
- Function name: quest_mansi
- Runtime: Python 3.11
- Handler: lambda_handler.handler
- Timeout: 5 minutes
- Environment variables:
  - BUCKET = rearc-quest-mansi
  - BLS_PREFIX = bls/pr/
  - POP_KEY = api/population.json
  - USER_AGENT = Mansi Gangakhedkar (email)

### SQS
- Queue name: quest_mansi_queue
- Queue ARN: arn:aws:sqs:us-east-2:254673923303:quest_mansi_queue

### S3 Event Notification → SQS
- Bucket: rearc-quest-mansi
- Event: ObjectCreated (All)
- Prefix: api/
- Suffix: population.json
- Destination: quest_mansi_queue

### SQS Access Policy (to allow S3 publish)
```json
{
  "Version": "2012-10-17",
  "Id": "__default_policy_ID",
  "Statement": [
    {
      "Sid": "__owner_statement",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::254673923303:root"
      },
      "Action": "SQS:*",
      "Resource": "arn:aws:sqs:us-east-2:254673923303:quest_mansi_queue"
    },
    {
      "Sid": "AllowS3SendMessage",
      "Effect": "Allow",
      "Principal": {
        "Service": "s3.amazonaws.com"
      },
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:us-east-2:254673923303:quest_mansi_queue",
      "Condition": {
        "StringEquals": {
          "aws:SourceAccount": "254673923303"
        },
        "ArnLike": {
          "aws:SourceArn": "arn:aws:s3:::rearc-quest-mansi"
        }
      }
    }
  ]
}



## CITATIONS AND AI Support
This quest gave me an opportunnity to work on AWS, something that is a new platform for me. I wanted to challenge myself to tackle a new cloud, having primarily worked with Azure and Databricks.
After a lot of google search and chatgpt prompts these are some of the refrence videos I used for AWS and chatgpt helped me write this readme in a professional manner along with helping me connect my VSCode environment to AWS .

Github copilot is anoither tool that helped me with suggestions during the coding of Steps 1,2 and 3 with debugging and correcting my errors.(python env issues and downloading libraries)

Learning Resources

AWS Lambda Tutorial for Beginners
https://www.youtube.com/watch?v=EBSdyoO3goc

Amazon SQS Explained
https://www.youtube.com/watch?v=CyYZ3adwboc

S3 Event Notifications to SQS / Lambda
https://www.youtube.com/watch?v=VQ9Qn4z6P7Q

Connecting VS Code
https://www.youtube.com/watch?v=nQcRgx6JSWM

Python URL Requests
https://www.youtube.com/watch?v=tb8gHvYlCFs  

Python URL Requests
https://www.youtube.com/watch?v=tb8gHvYlCFs  
