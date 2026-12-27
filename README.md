<div align="center">

# Telegram Group and Channel Member Adder

**A Python-powered Telegram Member Adder that starts a DataScrapify campaign, tracks its process, and exports the campaign result to a JSON file.**

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)
![DataScrapify](https://img.shields.io/badge/Powered%20by-DataScrapify-00C4B3)
![Output](https://img.shields.io/badge/Output-JSON-brightgreen)

</div>

## Overview

This project provides a Python interface for the DataScrapify [Telegram Group Channel Member Adder](https://www.datascrapify.com/product/Telegram-Group-Channel-Member-Adder).

Pass a registered Telegram account number, destination group ID, source type, member list, campaign name, and delay. The script starts the campaign, waits for its `processId` to finish, retrieves the campaign result, and saves the API response as a local JSON file.

**Consent and authorization:** Use this tool only for destination groups you administer and for people who have explicitly opted in to being added. Do not use it for unsolicited bulk additions. Follow Telegram and DataScrapify terms and applicable privacy laws.

## Features

- Fetch destination groups linked to a registered Telegram account.
- Add members using usernames (`sourceType=1`) or mobile numbers (`sourceType=3`), as described in the supplied API guide.
- Pass `ProfileList` as a comma-separated list or a text file.
- Configure campaign name, maximum limit, and delay.
- Start a campaign and capture its `processId`.
- Poll the result endpoint until a terminal status is returned.
- Export campaign metadata and per-member results to formatted UTF-8 JSON.
- Check an existing campaign by `processId`.
- Use the scraper from the command line or import it into another Python project.

## Requirements

- Python 3.9 or later
- DataScrapify account and API key
- Telegram account registered with DataScrapify
- Access to the [Telegram Group Channel Member Adder](https://www.datascrapify.com/product/Telegram-Group-Channel-Member-Adder)

## Installation

```bash
pip install -r requirements.txt
```

## Configure your DataScrapify API key

1. Sign in to [DataScrapify](https://datascrapify.com/).
2. Generate or copy your API key from [My Profile](https://datascrapify.com/user/myprofile).
3. Register your Telegram account at [Telegram Auth](https://www.datascrapify.com/user/TelegramAuth).

**Windows CMD**
```cmd
set DATASCRAPIFY_API_KEY=YOUR_DATASCRAPIFY_API_KEY
```

**Windows PowerShell**
```powershell
$env:DATASCRAPIFY_API_KEY="YOUR_DATASCRAPIFY_API_KEY"
```

**Linux / macOS**
```bash
export DATASCRAPIFY_API_KEY="YOUR_DATASCRAPIFY_API_KEY"
```

Do not commit your API key to GitHub. You may alternatively pass `--api-key YOUR_API_KEY` before the subcommand.

## Usage

### Step 1 — Fetch Telegram groups

```bash
python telegram_member_adder.py groups --telegram-number "812"
```

The response is saved to `telegram_groups.json`. Select the destination group ID from that response.

### Step 2 — Prepare an opted-in member list

Create `members.txt`, with one username per line:

```text
username1
username2
username3
```

For phone-number mode, put one opted-in phone number per line in `phone_numbers.txt`, using the format accepted by your DataScrapify account.

Only include people who have explicitly agreed to be added to this group.

### Step 3 — Start a member-adder campaign

**Usernames (`sourceType=1`)**

```bash
python telegram_member_adder.py add --telegram-number "812" --group-id "456" --camp-name "opt_in_batch_01" --source-type 1 --input-file members.txt --max-limit 3 --delay 10 --output members_result.json
```

**Mobile numbers (`sourceType=3`)**

```bash
python telegram_member_adder.py add --telegram-number "812" --group-id "456" --camp-name "opt_in_phone_batch_01" --source-type 3 --input-file phone_numbers.txt --max-limit 3 --delay 10 --output phone_result.json
```

The examples use a maximum limit of three, matching the sample list size. Keep the limit within the number of supplied opted-in members and your account/API permissions.

You can also pass a comma-separated list:

```bash
python telegram_member_adder.py add --telegram-number "812" --group-id "456" --camp-name "opt_in_batch_02" --source-type 1 --profile-list "username1,username2" --max-limit 2
```

Polling options:

```bash
python telegram_member_adder.py add --telegram-number "812" --group-id "456" --camp-name "opt_in_batch_03" --source-type 1 --input-file members.txt --max-limit 3 --delay 10 --poll-interval 5 --max-wait 3600 --output members_result.json
```

### Step 4 — Check an existing campaign

```bash
python telegram_member_adder.py result --process-id "YOUR_PROCESS_ID" --output campaign_result.json
```

## Command-line parameters

| Parameter | Required | Default | Description |
|---|---:|---|---|
| `--api-key` | No* | Environment variable | DataScrapify API key. |
| `groups` | For group lookup | — | Fetch registered account groups. |
| `add` | For member campaign | — | Start member-adder campaign and export result. |
| `result` | For existing campaign | — | Check campaign by process ID. |
| `--telegram-number` | Groups/add | — | Registered Telegram account number. |
| `--group-id` | Add | — | Destination group ID from groups response. |
| `--camp-name` | Add | — | Unique campaign name. |
| `--source-type` | Add | — | `1` for usernames; `3` for mobile numbers. |
| `--profile-list` | One list input | — | Comma-separated usernames or phone numbers. |
| `--input-file` | One list input | — | Text file containing one entry per line. |
| `--max-limit` | No | Number of entries | Must be between 1 and supplied list size. |
| `--delay` | No | `10` | Delay passed to API as a string. |
| `--poll-interval` | No | `5` seconds | Time between result checks. |
| `--max-wait` | No | `3600` seconds | Maximum polling duration. |
| `--process-id` | Result | — | Existing campaign process ID. |
| `--output` | No | Command-specific JSON filename | Output file path. |

\* Set `DATASCRAPIFY_API_KEY` or pass `--api-key`.

## Use as a Python module

```python
import os
from telegram_member_adder import TelegramMemberAdder

client = TelegramMemberAdder(os.environ["DATASCRAPIFY_API_KEY"])

# Example entries must have explicitly opted in.
result = client.add_members(
    camp_name="python_opt_in_batch",
    source_type=1,  # 1 = usernames; 3 = mobile numbers
    group_id="456",
    profile_list=["username1", "username2"],
    telegram_number="812",
    max_limit=2,
    delay=10,
    poll_interval=5,
    max_wait=3600,
    output_file="members_result.json",
)

print("Success:", result["success"])
print("Process ID:", result["process_id"])
print("Records:", result["total_records"])
print("JSON file:", result["output_file"])
```

Fetch groups in Python:

```python
import os
import json
from telegram_member_adder import TelegramMemberAdder

client = TelegramMemberAdder(os.environ["DATASCRAPIFY_API_KEY"])
groups = client.get_groups("812")

with open("telegram_groups.json", "w", encoding="utf-8") as file:
    json.dump(groups, file, ensure_ascii=False, indent=2)
```

## API input

The campaign parameters follow the supplied API guide:

```json
{
  "camp_name": "test_campaign",
  "sourceType": "1",
  "groupid": "456",
  "ProfileList": "username1,username2",
  "max_limit": "2",
  "Telegram_Number": "812",
  "delay": "10"
}
```

Headers:

```http
Accept: application/json
x_api_key: YOUR_DATASCRAPIFY_API_KEY
```

### Endpoints

**Fetch groups**
```http
POST https://api.datascrapify.com/api/Tool/GetTelegramGroup?Telegram_Number=812
```

**Start member-adder campaign**
```http
POST https://www.datascrapify.com/api/Tool/TelegramMemberAdder
```

**Retrieve campaign result**
```http
GET https://www.datascrapify.com/api/Tool/GetCampResult?processId=YOUR_PROCESS_ID
```

The implementation preserves the two API hosts shown in your instructions.

## Campaign-start response

```json
{
  "status": "300",
  "processId": "processid",
  "msg": "",
  "output": null
}
```

The script reads `processId` and polls `GetCampResult`.

## JSON output

The result file contains the API response, including campaign metadata and the `data` array. The supplied example includes `Profile_Link`, `Message`, `Status`, and `Failed_Reason`.

Illustrative structure:

```json
{
  "camp_name": "test_campaign",
  "status": "Complete",
  "reason_message": "",
  "total": "2",
  "data": [
    {
      "Profile_Link": "username1",
      "Message": "456",
      "Status": "Success",
      "Failed_Reason": ""
    },
    {
      "Profile_Link": "username2",
      "Message": "456",
      "Status": "Failed",
      "Failed_Reason": "Example API failure reason"
    }
  ]
}
```

The script saves the API response without renaming its fields.

## Return value

`add_members()` returns a dictionary containing:

- `success`: Whether the final status indicates completion/success.
- `process_id`: DataScrapify process identifier.
- `campaign_name`: Campaign name passed to the API.
- `total_records`: API `total` value, or number of returned records.
- `output_file`: Absolute path to the JSON file.
- `data`: Per-member records from the `data` array.
- `result`: Complete result object from the API.
- `campaign_response`: Initial campaign-start response.

## How it works

1. Read the API key from the environment or command line.
2. Fetch groups if requested.
3. Build the campaign request using the supplied values.
4. Start `TelegramMemberAdder` and capture `processId`.
5. Poll `GetCampResult` until a terminal status is returned.
6. Save the complete API result as formatted UTF-8 JSON.

## Troubleshooting

**Missing API key:** Set `DATASCRAPIFY_API_KEY` or pass `--api-key`.

**Telegram account not registered:** Register it through the DataScrapify Telegram Auth page.

**Invalid source type:** The supplied guide describes `1` for usernames and `3` for mobile numbers.

**No processId:** Check the API response, account permissions, endpoint availability, and required parameters.

**Campaign timed out:** Use the `result` command with the saved process ID to check again later.

**Member addition failed:** Review each record's `Status` and `Failed_Reason`. Telegram permissions, privacy settings, account restrictions, and other API rules may prevent an addition.

## Responsible use

Only add people who explicitly consented to joining the destination group, and only to groups you are authorized to administer. Do not use this software for unsolicited bulk additions or to bypass Telegram restrictions. Follow Telegram's and DataScrapify's terms, applicable privacy/data-protection laws, and your organization's data-handling requirements. Protect API keys and exported personal data.

## DataScrapify product

[Telegram Group Channel Member Adder](https://www.datascrapify.com/product/Telegram-Group-Channel-Member-Adder)

## License

Add the license that applies to this repository. If you choose MIT, include the full MIT License text in a `LICENSE` file.
