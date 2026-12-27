#!/usr/bin/env python3
"""DataScrapify Telegram Member Adder API client.
Use only for people who explicitly opted in to joining the destination group.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

GROUPS_URL = "https://api.datascrapify.com/api/Tool/GetTelegramGroup"
ADD_URL = "https://www.datascrapify.com/api/Tool/TelegramMemberAdder"
RESULT_URL = "https://www.datascrapify.com/api/Tool/GetCampResult"


class DataScrapifyError(RuntimeError):
    pass


def decode_response(response):
    response.raise_for_status()
    try:
        value = response.json()
    except requests.exceptions.JSONDecodeError:
        value = json.loads(response.text)
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            pass
    return value


def save_json(data, filename):
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path.resolve())


def parse_profiles(profile_list=None, input_file=None):
    values = []
    if profile_list:
        values.extend(profile_list.replace("\\n", ",").split(","))
    if input_file:
        values.extend(Path(input_file).read_text(encoding="utf-8-sig").replace("\\r\\n", "\\n").replace("\\n", ",").split(","))
    result, seen = [], set()
    for item in values:
        item = item.strip().strip('"').strip("'")
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    if not result:
        raise ValueError("Provide members with --profile-list or --input-file.")
    return result


class TelegramMemberAdder:
    def __init__(self, api_key, timeout=60, verify_tls=True):
        if not api_key or not api_key.strip():
            raise ValueError("API key required. Set DATASCRAPIFY_API_KEY.")
        self.timeout = timeout
        self.verify_tls = verify_tls
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "x_api_key": api_key.strip(),
            "User-Agent": "DataScrapify-Telegram-Member-Adder/1.0",
        })

    def _request(self, method, url, params=None):
        try:
            response = self.session.request(method, url, params=params,
                timeout=self.timeout, verify=self.verify_tls)
            data = decode_response(response)
        except requests.RequestException as exc:
            raise DataScrapifyError(f"HTTP request failed: {exc}") from exc
        if isinstance(data, dict) and str(data.get("status", "")).lower() in {
            "error", "failed", "failure", "401", "403"
        }:
            raise DataScrapifyError(data.get("msg") or data.get("message") or str(data))
        return data

    def get_groups(self, telegram_number):
        return self._request("POST", GROUPS_URL, {"Telegram_Number": str(telegram_number)})

    def start_campaign(self, camp_name, source_type, group_id, profile_list,
                       telegram_number, max_limit=None, delay=10):
        if source_type not in (1, 3):
            raise ValueError("source_type must be 1 (username) or 3 (mobile number).")
        profiles = [str(x).strip() for x in profile_list if str(x).strip()]
        if not profiles:
            raise ValueError("profile_list must not be empty.")
        if max_limit is None:
            max_limit = len(profiles)
        if max_limit < 1 or max_limit > len(profiles):
            raise ValueError("max_limit must be between 1 and the number of supplied members.")
        params = {
            "camp_name": camp_name,
            "sourceType": str(source_type),
            "groupid": str(group_id),
            "ProfileList": ",".join(profiles),
            "max_limit": str(max_limit),
            "Telegram_Number": str(telegram_number),
            "delay": str(delay),
        }
        response = self._request("POST", ADD_URL, params)
        if not isinstance(response, dict):
            raise DataScrapifyError(f"Unexpected campaign response: {response!r}")
        process_id = response.get("processId") or response.get("ProcessId")
        if not process_id:
            raise DataScrapifyError("Campaign response has no processId: " + json.dumps(response))
        return response

    def get_campaign_result(self, process_id):
        return self._request("GET", RESULT_URL, {"processId": process_id})

    def wait_for_campaign(self, process_id, poll_interval=5, max_wait=3600, progress_callback=None):
        terminal = {"complete", "completed", "success", "failed", "failure", "error", "stopped"}
        start = time.monotonic()
        while True:
            result = self.get_campaign_result(process_id)
            if progress_callback:
                progress_callback(result)
            if isinstance(result, dict):
                status = str(result.get("status", "")).lower()
                if status in terminal:
                    return result
            if time.monotonic() - start >= max_wait:
                raise TimeoutError(f"Timed out waiting for {process_id}; check it later with the result command.")
            time.sleep(max(0.5, poll_interval))

    def add_members(self, camp_name, source_type, group_id, profile_list,
                    telegram_number, max_limit=None, delay=10, poll_interval=5,
                    max_wait=3600, output_file="telegram_member_adder_result.json",
                    progress_callback=None):
        campaign = self.start_campaign(camp_name, source_type, group_id, profile_list,
                                       telegram_number, max_limit, delay)
        process_id = str(campaign.get("processId") or campaign.get("ProcessId"))
        result = self.wait_for_campaign(process_id, poll_interval, max_wait, progress_callback)
        records = result.get("data", []) if isinstance(result, dict) else []
        if not isinstance(records, list):
            records = []
        output = save_json(result, output_file)
        try:
            total = int(result.get("total", len(records)))
        except (TypeError, ValueError):
            total = len(records)
        return {
            "success": str(result.get("status", "")).lower() in {"complete", "completed", "success"},
            "process_id": process_id,
            "campaign_name": camp_name,
            "total_records": total,
            "output_file": output,
            "data": records,
            "result": result,
            "campaign_response": campaign,
        }


def main():
    parser = argparse.ArgumentParser(description="DataScrapify Telegram Member Adder JSON exporter.")
    parser.add_argument("--api-key", default=os.getenv("DATASCRAPIFY_API_KEY"))
    parser.add_argument("--timeout", type=int, default=60)
    sub = parser.add_subparsers(dest="command", required=True)

    groups = sub.add_parser("groups")
    groups.add_argument("--telegram-number", required=True)
    groups.add_argument("--output", default="telegram_groups.json")

    add = sub.add_parser("add")
    add.add_argument("--telegram-number", required=True)
    add.add_argument("--group-id", required=True)
    add.add_argument("--camp-name", required=True)
    add.add_argument("--source-type", type=int, choices=(1, 3), required=True)
    add.add_argument("--profile-list")
    add.add_argument("--input-file")
    add.add_argument("--max-limit", type=int)
    add.add_argument("--delay", default="10")
    add.add_argument("--poll-interval", type=float, default=5)
    add.add_argument("--max-wait", type=float, default=3600)
    add.add_argument("--output", default="telegram_member_adder_result.json")

    result = sub.add_parser("result")
    result.add_argument("--process-id", required=True)
    result.add_argument("--output", default="campaign_result.json")

    args = parser.parse_args()
    if not args.api_key:
        parser.error("Set DATASCRAPIFY_API_KEY or provide --api-key.")
    client = TelegramMemberAdder(args.api_key, args.timeout)
    try:
        if args.command == "groups":
            print("Groups JSON:", save_json(client.get_groups(args.telegram_number), args.output))
        elif args.command == "result":
            print("Result JSON:", save_json(client.get_campaign_result(args.process_id), args.output))
        else:
            members = parse_profiles(args.profile_list, args.input_file)
            def progress(value):
                if isinstance(value, dict):
                    print("Status:", value.get("status", "Pending"), "| total:", value.get("total", "pending"))
            result = client.add_members(
                args.camp_name, args.source_type, args.group_id, members,
                args.telegram_number, args.max_limit, args.delay,
                args.poll_interval, args.max_wait, args.output, progress
            )
            print("Success:", result["success"])
            print("Process ID:", result["process_id"])
            print("Records:", result["total_records"])
            print("JSON file:", result["output_file"])
        return 0
    except (DataScrapifyError, TimeoutError, ValueError, OSError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
