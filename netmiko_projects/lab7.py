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
    "interfaces": {
        "GigabitEthernet0/0": {
            "address": "",
            "netmask": "",
            "description": "LINK_TO_DSW1",
        },
        "GigabitEthernet1/0": {
            "address": "10.0.12.1",
            "netmask": "255.255.255.252",
            "description": "LINK_TO_R3",
        },
    },
}
r2 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.144",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R2",
    "interfaces": {
        "GigabitEthernet0/0": {
            "address": "",
            "netmask": "",
            "description": "LINK_TO_DSW2",
        },
        "GigabitEthernet1/0": {
            "address": "10.0.13.1",
            "netmask": "255.255.255.252",
            "description": "LINK_TO_R3",
        },
    },
}
r3 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.44",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "R3",
    "interfaces": {
        "GigabitEthernet1/0": {
            "address": "10.0.12.2",
            "netmask": "255.255.255.252",
            "description": "LINK_TO_R1",
        },
        "GigabitEthernet2/0": {
            "address": "10.0.13.2",
            "netmask": "255.255.255.252",
            "description": "LINK_TO_R2",
        },
    },
}
results = []
devices = [r1, r2, r3]


def ping_checker(device_name, net_connect):
    nodes = net_connect.send_command("sh cdp n det | i IP")
    nodes_list = nodes.splitlines()
    for node in nodes_list:
        node = node.removeprefix("  IP address: ")
        # node = "2.2.2.2"
        print(f"{device_name} is pinging {node}")
        ping_node = net_connect.send_command(f"ping {node}", read_timeout=30)
        ping_output = ping_node.splitlines()
        ping_result = ping_output[-1]
        if "is 0 percent" in ping_result:
            print(f"[-] {device_name} cannot reach {node}")
            ping_status = "FAILED"
        else:
            print(f"[+] {device_name} successfully pinged {node}")
            ping_status = "SUCCESS"

        return ping_status


def interface_setter(device_name, interfaces, net_connect):
    interfaces_settings = []

    error_keywords = [
        "Invalid input",
        "Incomplete command",
        "Error",
        "Aborted",
        "Failed",
    ]
    for interface, settings in interfaces.items():
        interfaces_settings.append(f"interface {interface}")
        if settings["address"] != "":
            interfaces_settings.append(
                f"ip address {settings["address"]} {settings["netmask"]}"
            )
        if settings["description"] != "":
            interfaces_settings.append(f"description {settings["description"]}")
        interfaces_settings.append("no sh")
        interfaces_settings.append("exit")

    make_interfaces = net_connect.send_config_set(interfaces_settings)
    if any(error in make_interfaces for error in error_keywords):
        print(f"[-] {device_name} Some issues with configurations ")
        # config_status = "FAILED"
        deploying_status = "FAILED"
        for error in error_keywords:
            if error in make_interfaces:
                print(f"[!] {device_name} !!!!{error}!!!!!")
    else:
        print(f"[+] {device_name} configurations are deployed")
        config_status = "SUCCESS"
        deploying_status = "SUCCESS"
        save_configs = net_connect.save_config()
        if any(error in save_configs for error in error_keywords):
            print(f"[-] {device_name} Some issues with saving configurations")
            save_status = "FAILED"
            for error in error_keywords:
                if error in make_interfaces:
                    print(f"[!] {device_name} !!!!{error}!!!!!")
        else:
            print(f"[+] {device_name} configurations are saved")
            save_status = "SUCCESS"

    # if config_status == "SUCCESS" and save_status == "SUCCESS":
    #    deploying_status = "SUCCESS"
    # elif config_status == "FAILED" and save_status == "FAILED":
    #    deploying_status = "FAILED"
    # else:
    #    deploying_status = "PARTIAL"

    return deploying_status


def interface_verifier(device_name, interfaces, net_connect):
    # interface_verified_counter = 0
    interfaces_status_list = []
    for interface, settings in interfaces.items():
        interface_status_dict = {}
        show_run_interface = net_connect.send_command(
            f"sh run | s {interface}"
        ).splitlines()
        try:
            if interface in show_run_interface[0]:
                print(f"[+] {device_name} {interface} exists")
                interface_status = "CORRECT"
                for line in show_run_interface:
                    if "description" in line:
                        if (
                            settings["description"] in line
                            or settings["description"] == ""
                        ):
                            print(f"[+] {device_name} description is correct")
                            description_status = "CORRECT"
                        else:
                            print(f"[-] {device_name} description is incorrect")
                            description_status = "WRONG"
                    if "address" in line:
                        if settings["address"] in line or settings["address"] == "":
                            print(f"[+] {device_name} address is correct")
                            address_status = "CORRECT"
                        elif settings["address"] not in line:
                            print(f"[-] {device_name} address is incorrect")
                            address_status = "WRONG"
                        if settings["netmask"] in line or settings["netmask"] == "":
                            print(f"[+] {device_name} netmask is correct")
                            netmask_status = "CORRECT"
                        elif settings["netmask"] not in line:
                            print(f"[-] {device_name} netmask is incorrect")
                            netmask_status = "WRONG"

            if (
                interface_status == "CORRECT"
                and description_status == "CORRECT"
                and address_status == "CORRECT"
                and netmask_status == "CORRECT"
            ):
                print(f"[+] {device_name} interface {interface} configured correctly")
                interfaces_status_list.append("CORRECT")
            elif (
                interface_status == "WRONG"
                and description_status == "WRONG"
                and address_status == "WRONG"
                and netmask_status == "WRONG"
            ):
                print(f"[-] {device_name} interface {interface} configurations failed")
                interfaces_status_list.append("FAILED")
            else:
                print(f"[!] {device_name} interface {interface} partially configured ")
                interfaces_status_list.append("PARTIAL")
            # interface_status_dict = {
            #    "Interface Status": interface_status,
            #    "Description Status": description_status,
            #    "Address Status": address_status,
            #    "Netmask Status": netmask_status,
            # }
            # interface_verification.update({interface: interface_status_dict})
            # interfaces_verification.append(interface_verification)
            # print(interface_verification)

            # if interface_status == "CORRECT" and description_status == "CORRECT" and address_status == "CORRECT", netmask_status == "CORRECT":
            #    interface_verified_counter += 1
            #    print(f"[+] {device_name}  interfaces are verified")
            #    print(f"[+] {device_name}  interfaces are verified")
            # if interface_status == "WRONG" and description_status == "WRONG" and address_status == "WRONG", netmask_status == "WRONG":
            #    print(f"[-] {device_name} didn't come through verification")
            # else:
            #    print(f"[-] {device_name} didn't come through verification")

            # if "netmask" in line:
            #    if settings["netmask"] in line:
            #        print(f"[+] {device_name} netmask is correct")
            #        netmask_status = "CORRECT"
            #    else:
            #        print(f"[-] {device_name} netmask is incorrect")
            #        netmask_status = "WRONG"
        except IndexError:
            print(f"[-] {device_name} {interface} doesn't exist")
            interfaces_verification_status = "FAILED"
            continue
        # print(interfaces_verification)

    if all(int_status == "CORRECT" for int_status in interfaces_status_list):
        interfaces_verification_status = "SUCCESS"
    elif all(int_status == "FAILED" for int_status in interfaces_status_list):
        interfaces_verification_status = "FAILED"
    else:
        interfaces_verification_status = "PARTIAL"

    return interfaces_verification_status


def final_reporter(results):
    devices_success = 0
    partially_done = 0
    devices_failed = 0
    print(
        """
============================================================
                            FINAL SUMMARY                   
============================================================

Device      Deployment              Verification
------------------------------------------------------------

    """
    )
    for result in results:
        if result["Deployment"] == "SUCCESS" and result["Verification"] == "SUCCESS":
            devices_success += 1
        elif result["Deployment"] == "FAILED" and result["Verification"] == "FAILED":
            devices_failed += 1
        else:
            partially_done += 1
        print(
            f"{result["Device"]:<8}{result["Deployment"]:^20}{result["Verification"]:^25}"
        )

    print(
        f"""
------------------------------------------------------------
Devices successfull:    {devices_success}
Devices partially done: {partially_done}
Devices failed:         {devices_failed}

    """
    )

    if partially_done > 0 or devices_failed > 0:
        print(
            """
RESULT LAB 7: COMPLETED WITH ERRORS 
=============================================================
        """
        )
    else:
        print(
            """
RESULT LAB 7: COMPLETED SUCCESSFULLY
=============================================================
        """
        )

    # print("        ".join(str(v) for v in result.values()))
    # print(
    # f"{result['Device']:<10}{result['Connection']:<13}{result['IOS Version']:^10}{result['CPU']:^18}{result['Total Interfaces']:^3}{result['Operational interfaces']:^13}{result['Not operational interfaces']:^19}{result['Interfaces with issues']:^34}{result['Administratively disabled']:^24}{result['Uptime']:^23}{result['Status']:^8}"
    # )


for device in devices:
    dev_args = device.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    interfaces = dev_args.pop("interfaces")
    print(f"Connecting to {device_name}....")
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print(f"[+] {device_name} connection established")
            deploying_status = interface_setter(device_name, interfaces, net_connect)
            interfaces_verification_status = interface_verifier(
                device_name, interfaces, net_connect
            )
            ping_status = ping_checker(device_name, net_connect)

            if interfaces_verification_status == "SUCCESS" and ping_status == "SUCCESS":
                verification_status = "SUCCESS"
            elif interfaces_verification_status == "FAILED" and ping_status == "FAILED":
                verification_status = "FAILED"
            else:
                verification_status = "PARTIAL"

            result = {
                "Device": device_name,
                "Connection": "SUCCESS",
                "Deployment": deploying_status,
                "Verification": verification_status,
            }

            results.append(result)

    except NetmikoAuthenticationException as e:

        result = {
            "Device": device_name,
            "Connection": "FAILED",
            "Deployment": "FAILED",
            "Verification": "FAILED",
        }

        results.append(result)

        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")
        continue

    except NetmikoTimeoutException as e:

        result = {
            "Device": device_name,
            "Connection": "FAILED",
            "Deployment": "FAILED",
            "Verification": "FAILED",
        }

        results.append(result)

        print(f"{device_name} → authentication failed {str(e)}")
        continue
    except ConnectionException as e:

        result = {
            "Device": device_name,
            "Connection": "FAILED",
            "Deployment": "FAILED",
            "Verification": "FAILED",
        }

        results.append(result)

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")
        continue

final_reporter(results)
