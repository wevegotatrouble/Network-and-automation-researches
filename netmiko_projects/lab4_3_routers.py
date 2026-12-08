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
commands = """no interface Loopback10
"""
commands_list = []
for command in commands.splitlines():
    commands_list.append(command)

with ConnectHandler(**r1) as net_connect:
    net_connect.enable()
    make_settings = net_connect.send_config_set(commands_list)
    print(make_settings)
    # print(output)
    # if net_connect.check_config_mode() is True:
    #     print("You are still in config mode")
    # else:
    #     print("You are not in config mode")
    show_interfaces = net_connect.send_command("show ip int br | i up")
    show_run = net_connect.send_command("show run | s Loopback10")
    print(show_interfaces)
    print(show_run)
