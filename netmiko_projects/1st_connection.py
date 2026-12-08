#!/usr/bin/python3
from netmiko import ConnectHandler

cisco_router = {
    "device_type": "cisco_ios",
    "host": "192.168.122.226",
    "username": "admin",
    "password": "admin",
    "secret": "admin",
}

ssh = ConnectHandler(**cisco_router)

ssh.enable()

result = ssh.send_command("show ip int br | i up")
print(result)
