#!/usr/bin/python3
import getpass

from netmiko import ConnectHandler
from netmiko.exceptions import (
    ConnectionException,
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

password = getpass.getpass(prompt="Type your password ")
secret = getpass.getpass(prompt="Type your secret ")
r1 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.148",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R1",
}
r2 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.6",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R2",
}
r3 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.158",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R3",
}

results = []

devices = [r1, r2, r3]
for device in devices:
    dev_args = device.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            show_host = net_connect.send_command("show run | i hostname")
            hostname = show_host.strip("hostname ")
            print(f"Connection with {hostname} is established")
            print(
                """==========================================================================
                  NETWORK INTERFACE REPORT
    =========================================================================="""
            )
            print(
                f"""Device: {hostname}
    --------------------------------------------------------------------------"""
            )
            interfaces = net_connect.send_command("show ip int br")
            print(interfaces)
            print(
                """
    ------------------------------------------------------------
    Summary:
    ------------------------------------------------------------
                """
            )
            total_interfaces = interfaces.splitlines()[1:]
            total_interfaces_counter = 0
            up_up_counter = 0
            down_counter = 0
            for interface in total_interfaces:
                total_interfaces_counter += 1
                parts_of_the_interface_output = interface.split()
                status = parts_of_the_interface_output[-2]
                protocol = parts_of_the_interface_output[-1]
                if status == "up" and protocol == "up":
                    up_up_counter += 1
                elif status == "down" and protocol == "down":
                    down_counter += 1
                elif status == "up" and protocol == "down":
                    print(
                        f"While the status of the interface f{parts_of_the_interface_output[0]} is up, its protocol is down"
                    )
                else:
                    print(
                        f"While the protocol of the interface {parts_of_the_interface_output[1]} is up, its status is down"
                    )

            result = {
                "Device": hostname,
                "Total interfaces": total_interfaces_counter,
                "UP/UP": up_up_counter,
                "DOWN": down_counter,
            }

            results.append(result)
            print(f"Total interfaces: {total_interfaces_counter}")
            print(f"UP/UP           : {up_up_counter}")
            print(
                f"""DOWN            : {down_counter}

                """
            )
    except ConnectionException as e:
        print(f"{device_name} is unreachable {str(e)}")
        continue
    except NetmikoTimeoutException as e:
        print(f"{device_name} → connection timeout/failure {str(e)}")
        continue
    except NetmikoAuthenticationException as e:
        print(f"{device_name} → authentication failed {str(e)}")
        continue

print(
    """
==================================================
                  FINAL SUMMARY
==================================================

Device    Total Interfaces    UP/UP    DOWN    
"""
)
for result in results:
    print("   ".join(str(v).rjust(len(k)) for k, v in result.items()))


print(issubclass(NetmikoTimeoutException, ConnectionException))
