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
    "host": "192.168.122.115",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R1",
}
r2 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.144",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R2",
}
r3 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.44",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R3",
}
results = []
devices = [r1, r2, r3]


def device_reporter(device_name, net_connect):
    print(
        """==========================================================================
          NETWORK INTERFACE REPORT
=========================================================================="""
    )
    hostname = net_connect.send_command("show run | i hostname").removeprefix(
        "hostname "
    )
    print(f"Device: {device_name}")
    print(f"Hostname: {hostname}")
    show_ios = net_connect.send_command("show version | i Version").split()
    show_uptime = net_connect.send_command("show version | i uptime")
    show_cpu = net_connect.send_command("show process cpu | i utilization").split()
    ios_version = show_ios[show_ios.index("Version") + 1].strip(",")
    uptime = show_uptime.removeprefix(f"{hostname} uptime is ")
    cpu_utilization = show_cpu[show_cpu.index("seconds:") + 1].partition("%")
    cpu_usage = f"{cpu_utilization[0]}%"
    print(f"IOS Version: {ios_version}")
    print(f"Uptime: {uptime}")
    print(f"CPU Utilization: {cpu_usage}")
    if int(cpu_utilization[0]) < 50:
        cpu_status = "OK"
        print("CPU Status: OK")
    else:
        cpu_status = "HIGH"
        print("CPU Status: HIGH")

    return ios_version, uptime, cpu_usage, cpu_status


def interfaces_reporter(net_connect):
    interfaces = net_connect.send_command("show ip int br")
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
    admin_counter = 0
    issues_counter = 0
    for interface in total_interfaces:
        total_interfaces_counter += 1
        parts_of_the_interface_output = interface.split()
        status = parts_of_the_interface_output[-2]
        protocol = parts_of_the_interface_output[-1]
        if status == "up" and protocol == "up":
            up_up_counter += 1
        elif status == "down" and protocol == "down":
            if "administratively" == parts_of_the_interface_output[-3]:
                admin_counter += 1
            else:
                down_counter += 1
        elif status == "up" and protocol == "down":
            issues_counter += 1
            print(
                f"While the status of the interface {parts_of_the_interface_output[0]} is up, its protocol is down"
            )
        else:
            print(
                f"While the protocol of the interface {parts_of_the_interface_output[0]} is up, its status is down"
            )

    print(f"Total interfaces: {total_interfaces_counter}")
    print(f"Operational interfaces:               {up_up_counter}")
    print(f"Not operational interfaces:           {down_counter}")
    print(f"Administratively disabled interfaces: {admin_counter}")
    print(f"Interfaces with issues:               {issues_counter}")
    return (
        total_interfaces_counter,
        up_up_counter,
        down_counter,
        admin_counter,
        issues_counter,
    )


#
# def final_reporter():
#    print(
#        """
#    ==================================================
#                     FINAL SUMMARY
#    ==================================================
#
#    Device    IOS Version        CPU           Interfaces     Status
#    """
#    )
#    for result in results:
#        print("        ".join(str(v).rjust(len(k)) for k, v in result.items()))
#


def final_reporter():
    print(
        """
===========================================================================================================================================================================
                                                                    FINAL SUMMARY                               
============================================================================================================================================================================

Device   Connection    IOS Version      CPU       Total   Operational   Not operational    Interfaces with issues     Administratively disabled       Uptime          Status
    """
    )
    for result in results:
        # print(result)
        # print("        ".join(str(v) for v in result.values()))
        print(
            f"{result['Device']:<10}{result['Connection']:<13}{result['IOS Version']:^10}{result['CPU']:^18}{result['Total Interfaces']:^3}{result['Operational interfaces']:^13}{result['Not operational interfaces']:^19}{result['Interfaces with issues']:^34}{result['Administratively disabled']:^24}{result['Uptime']:^23}{result['Status']:^8}"
        )


for device in devices:
    dev_args = device.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    print(f"Connecting to {device_name}....")
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print("CONNECTION: OK")
            ios_version, uptime, cpu_usage, cpu_status = device_reporter(
                device_name, net_connect
            )
            (
                total_interfaces_counter,
                up_up_counter,
                down_counter,
                admin_counter,
                issues_counter,
            ) = interfaces_reporter(net_connect)
            result = {
                "Device": device_name,
                "Connection": "SUCCESS",
                "IOS Version": ios_version,
                "CPU": cpu_usage,
                "Total Interfaces": total_interfaces_counter,
                "Operational interfaces": up_up_counter,
                "Not operational interfaces": down_counter,
                "Administratively disabled": admin_counter,
                "Interfaces with issues": issues_counter,
                "Uptime": uptime,
                "Status": cpu_status,
            }

            results.append(result)

    except NetmikoAuthenticationException as e:

        result = {
            "Device": device_name,
            "Connection": "AUTH FAILED",
            "IOS Version": "N/A",
            "CPU": "N/A",
            "Total Interfaces": "N/A",
            "Operational interfaces": "N/A",
            "Not operational interfaces": "N/A",
            "Administratively disabled": "N/A",
            "Interfaces with issues": "N/A",
            "Uptime": "N/A",
            "Status": "N/A",
        }

        results.append(result)

        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")
        continue
    except NetmikoTimeoutException as e:

        result = {
            "Device": device_name,
            "Connection": "TIMEOUT",
            "IOS Version": "N/A",
            "CPU": "N/A",
            "Total Interfaces": "N/A",
            "Operational interfaces": "N/A",
            "Not operational interfaces": "N/A",
            "Administratively disabled": "N/A",
            "Interfaces with issues": "N/A",
            "Uptime": "N/A",
            "Status": "N/A",
        }

        results.append(result)

        print("CONNECTION: FAILED")
        print(f"{device_name} → connection timeout/failure {str(e)}")
        continue
    except ConnectionException as e:

        result = {
            "Device": device_name,
            "Connection": "CONNECTION ISSUE",
            "IOS Version": "N/A",
            "CPU": "N/A",
            "Total Interfaces": "N/A",
            "Operational interfaces": "N/A",
            "Not operational interfaces": "N/A",
            "Administratively disabled": "N/A",
            "Interfaces with issues": "N/A",
            "Uptime": "N/A",
            "Status": "N/A",
        }

        results.append(result)

        print("CONNECTION: FAILED")
        print(f"{device_name} is unreachable {str(e)}")
        continue

final_reporter()
