#!/usr/bin/env python3
import argparse
import subprocess
import os
import sys
import requests
import time

def run_command(command):
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"Error: {e.stderr.strip()}")
        sys.exit(1)

def git_auth(client_id):
    device_code_url = "https://github.com/login/device/code"
    token_url = "https://github.com/login/oauth/access_token"
    user_url = "https://api.github.com/user"

    # Request device code
    data = {"client_id": client_id, "scope": "user:email"}
    response = requests.post(device_code_url, json=data, headers={'Accept': 'application/json'})
    if response.status_code != 200:
        print(f"Failed to get device code: {response.status_code} {response.text}")
        return
    device_data = response.json()
    device_code = device_data['device_code']
    user_code = device_data['user_code']
    verification_uri = device_data['verification_uri']
    interval = device_data['interval']

    print(f"Go to {verification_uri} and enter the code: {user_code}")
    print("Waiting for authorization...")

    # Poll for access token
    for _ in range(120):  # Max 120 attempts
        response = requests.post(token_url, data={
            "client_id": client_id,
            "device_code": device_code,
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code"
        }, headers={'Accept': 'application/json'})
        token_data = response.json()
        if 'access_token' in token_data:
            access_token = token_data['access_token']
            break
        elif token_data.get('error') == 'authorization_pending':
            time.sleep(interval)
            continue
        else:
            print(f"Authorization failed: {token_data}")
            return
    else:
        print("Authorization timeout.")
        return

    # Get user info
    headers = {'Authorization': f'token {access_token}'}
    response = requests.get(user_url, headers=headers)
    if response.status_code != 200:
        print("Failed to fetch user info.")
        return
    user_data = response.json()
    name = user_data['name']
    email = user_data['email'] or user_data['login'] + '@users.noreply.github.com'  # Fallback

    # Set global git config
    run_command(f"git config --global user.name '{name}'")
    run_command(f"git config --global user.email '{email}'")

    print(f"Git configured with name: {name}, email: {email}")

def git_new():
    if os.path.exists('.git'):
        print("Git repository already exists here.")
        return
    run_command("git init")
    print("New git repository initialized.")

def git_link(remote_url):
    if not os.path.exists('.git'):
        print("No git repository found. Run 'gitgot new' first.")
        return
    run_command(f"git remote add origin {remote_url}")
    print(f"Linked to remote repository: {remote_url}")

def git_up(message):
    if not os.path.exists('.git'):
        print("No git repository found.")
        return
    run_command("git add .")
    run_command(f"git commit -m '{message}'")
    run_command("git push origin main")
    print("Changes pushed successfully.")

def git_down():
    if not os.path.exists('.git'):
        print("No git repository found.")
        return
    run_command("git fetch origin")
    run_command("git pull origin main")
    print("Repository updated.")

def git_pr():
    if not os.path.exists('.git'):
        print("No git repository found.")
        return
    run_command("gh pr create")
    print("Pull request created.")

CLIENT_ID = "Iv23lievtaQj4WO1t8yN"

def main():
    parser = argparse.ArgumentParser(description="Git and GitHub made easy.")
    parser.add_argument('command', choices=['auth', 'new', 'link', 'up', 'down', 'pr'], help="Command to run")
    parser.add_argument('--remote', help="Remote URL for link command")
    parser.add_argument('--message', '-m', help="Commit message for up command")

    args = parser.parse_args()

    if args.command == 'auth':
        git_auth(CLIENT_ID)
    elif args.command == 'new':
        git_new()
    elif args.command == 'link':
        if not args.remote:
            print("Error: --remote required for link command")
            sys.exit(1)
        git_link(args.remote)
    elif args.command == 'up':
        if not args.message:
            print("Error: --message required for up command")
            sys.exit(1)
        git_up(args.message)
    elif args.command == 'down':
        git_down()
    elif args.command == 'pr':
        git_pr()

if __name__ == '__main__':
    main()
