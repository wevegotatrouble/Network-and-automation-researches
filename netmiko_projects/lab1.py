#!/usr/bin/python3

import getpass

from netmiko import ConnectHandler

password = getpass.getpass(prompt="Type your password ")
secret = getpass.getpass(prompt="Type your secret ")
r1 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.241",
    "username": "admin",
    "password": password,
    "secret": secret,
}

with ConnectHandler(**r1) as net_connect:

    net_connect.enable()
    check_cli = net_connect.find_prompt()
    version = net_connect.send_command("show version")
    interface_brief = net_connect.send_command("show ip int br")

    print(f"Device prompt: {check_cli}")
    print(
        f"""THE OUTPUT BELOW MUST SHOW YOU THE DEVICE'S VERSION 
    {version}
    """
    )
    print(
        f"""THE OUTPUT BELOW MUST SHOW YOU THE DEVICE'S INTERFACES
    {interface_brief}
    """
    )

    net_connect.disconnect()
    final_prompt = net_connect.find_prompt()
    print(final_prompt)
