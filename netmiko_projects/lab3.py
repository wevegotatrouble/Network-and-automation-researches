#!/usr/bin/python3
import getpass
from datetime import datetime
from pathlib import Path

from netmiko import ConnectHandler

current_time = datetime.now()
formatted_time = current_time.strftime("%B_%d_%Y_%I_%M_%p")


# password = getpass.getpass(prompt="Type your password ")
# secret = getpass.getpass(prompt="Type your secret ")
# r1 = {
#    "device_type": "cisco_ios",
#    "host": "192.168.122.226",
#    "username": "admin",
#    "password": password,
#    "secret": secret,
# }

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
data = []

with ConnectHandler(**dsw2) as net_connect:

    net_connect.enable()
    show_run = net_connect.send_command("show run")
    hostname = net_connect.find_prompt()
    data.append(show_run.splitlines())
    for text in data:
        if "bytes" in text[2]:
            print("Configuration successfully retrive!")
        else:
            print("Configuration retriviation failed!")
    file_path = Path(f"backup/{hostname[:-1]}_running_config_{formatted_time}.txt")
    file_path.parent.mkdir(exist_ok=True, parents=True)
    with open(file_path, "w", encoding="utf-8") as f:
        for lines in data:
            for line in lines:
                f.writelines(f"{line}\n")
    print("Backup's successfully written:")
print(file_path)
