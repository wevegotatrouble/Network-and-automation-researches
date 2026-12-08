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
    "host": "192.168.122.5",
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
    print(f"Connecting to {device_name}....")
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print("CONNECTION: OK")
            print(
                """==========================================================================
                  NETWORK INTERFACE REPORT
=========================================================================="""
            )
            print(f"Device: {device_name}")
            hostname = net_connect.send_command("show run | i hostname").removeprefix(
                "hostname "
            )
            print(f"Hostname: {hostname}")
            show_ios = net_connect.send_command("show version | i Version").split()
            show_uptime = net_connect.send_command("show version | i uptime")
            show_cpu = net_connect.send_command(
                "show process cpu | i utilization"
            ).split()
            ios_version = show_ios[show_ios.index("Version") + 1].strip(",")
            uptime = show_uptime.removeprefix(f"{hostname} uptime is ")
            cpu_utilization = show_cpu[show_cpu.index("seconds:") + 1].partition("%")
            print(f"IOS Version: {ios_version}")
            print(f"Uptime: {uptime}")
            print(f"CPU Utilization: {cpu_utilization[0]}%")
            if int(cpu_utilization[0]) < 50:
                cpu_status = "OK"
                print("CPU Status: OK")
            else:
                cpu_status = "HIGH"
                print("CPU Status: HIGH")
            interfaces = net_connect.send_command("show ip int br")
            # print(interfaces)
            print(
                """
------------------------------------------------------------
Interfaces:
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
                        f"While the status of the interface {parts_of_the_interface_output[0]} is up, its protocol is down"
                    )
                else:
                    print(
                        f"While the protocol of the interface {parts_of_the_interface_output[0]} is up, its status is down"
                    )

            result = {
                "Device": device_name,
                "IOS Version": ios_version,
                "CPU": f"{cpu_utilization[0]}%",
                "Interfaces": total_interfaces_counter,
                "Status": cpu_status,
            }

            results.append(result)
            print(f"Total interfaces: {total_interfaces_counter}")
            print(f"UP/UP           : {up_up_counter}")
            print(
                f"""DOWN            : {down_counter}

               """
            )
    except ConnectionException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} is unreachable {str(e)}")
        continue
    except NetmikoTimeoutException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → connection timeout/failure {str(e)}")
        continue
    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")
        continue

print(
    """
==================================================
                 FINAL SUMMARY
==================================================

Device   IOS Version   CPU    Interfaces    Status
"""
)
for result in results:
    print("   ".join(str(v).rjust(len(k)) for k, v in result.items()))
