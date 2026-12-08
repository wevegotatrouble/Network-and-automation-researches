#!/usr/bin/python3
# import getpass
from pathlib import Path

from netmiko import ConnectHandler, NetmikoTimeoutException
from netmiko.exceptions import (
    ConnectionException,
    NetMikoAuthenticationException,
    NetMikoTimeoutException,
)

# password = getpass.getpass(prompt="Type your password ")
# secret = getpass.getpass(prompt="Type your secret ")

dsw2 = {
    "device_type": "cisco_ios_telnet",
    "host": "192.168.122.229",
    "port": "5008",
    "username": "",
    "password": "",
    "secret": "",
    "fast_cli": False,  # more reliable on slow GNS3 consoles
    "global_delay_factor": 2,
}

error_keywords = [
    "Invalid input",
    "Incomplete command",
    "Error",
    "Aborted",
    "Failed",
    "Command rejected",
]

# commands = []


def use_run_confg(device):
    dev_args = device.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    file_path = Path(
        "/home/bob/Documents/netmiko_projects/backup/DSW2_running_config_December_03_2026_03_10_PM.txt"
    )
    # with open(file_path, "r", encoding="utf-8") as f:
    #    lines = f.read().replace("\n", " ")
    #    for line in lines:
    #        # command = line.split()
    #        # line.rstrip("\n")
    #        commands.append(line)
    #        # commands.remove("!")
    #        # print(commands)

    try:
        with ConnectHandler(**device) as net_connect:
            net_connect.enable()
            print(f"[+] {device_name} is ready")
            output = net_connect.send_config_from_file(file_path)
            print(output)

    except NetMikoAuthenticationException as e:
        print("CONNECTION FAILED")
        print(f"{device_name} → authentication failed {str(e)}")

    except NetmikoTimeoutException as e:
        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreacheable {str(e)}")

    except ConnectionException as e:
        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreacheable {str(e)}")
    # print(commands)


use_run_confg(dsw2)
