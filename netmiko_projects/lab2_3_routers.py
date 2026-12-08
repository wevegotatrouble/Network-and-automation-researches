#!/usr/bin/python3

import getpass

from netmiko import ConnectHandler

password = getpass.getpass(prompt="Type your password ")
secret = getpass.getpass(prompt="Type your secret ")
r1 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.148",
    "username": "admin",
    "password": password,
    "secret": secret,
}
r2 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.5",
    "username": "admin",
    "password": password,
    "secret": secret,
}
r3 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.158",
    "username": "admin",
    "password": password,
    "secret": secret,
}
data = []

for device in r1, r2, r3:
    with ConnectHandler(**device) as net_connect:

        net_connect.enable()
        interface_brief = net_connect.send_command("show ip int br")
        lines = interface_brief.splitlines()
        print(
            """
        Interface Status Report
        =======================
        """
        )

        for line in lines:
            data.append(line.split())
        for line in data[1:]:
            if "administratively" in line[-3]:
                if "up" in line[-2] and line[-1]:
                    print(
                        f"""
                    {line[0]}
                    IP:     {line[1]} 
                    Status: {line[-3]} {line[-2]}
                    Protocol: {line[-1]}
                    Result: OK
                    """
                    )
                else:
                    print(
                        f"""
                    {line[0]}
                    IP:     {line[1]} 
                    Status: {line[-3]} {line[-2]}
                    Protocol: {line[-1]}
                    Result: DOWN
                    """
                    )
            else:
                if "up" in line[-2] and line[-1]:
                    print(
                        f"""
                    {line[0]}
                    IP:     {line[1]} 
                    Status: {line[-2]}
                    Protocol: {line[-1]}
                    Result: OK
                    """
                    )
                else:
                    print(
                        f"""
                    {line[0]}
                    IP:     {line[1]} 
                    Status: {line[-2]}
                    Protocol: {line[-1]}
                    Result: DOWN
                    """
                    )
