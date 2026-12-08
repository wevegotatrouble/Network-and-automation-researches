#!/usr/bin/python3
import getpass
import time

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

dsw1 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.169",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "DSW1",
    "etherchannel": {
        "group": 1,
        "protocol": "lacp",
        "mode": "active",
        "interfaces": ["Ethernet0/0", "Ethernet0/1"],
        "allowed_vlans": [10, 20, 99],
    },
    "vlans": {10: "USERS", 20: "SERVERS", 99: "MANAGEMENT"},
    "vlans_priorities": {10: 4096, 20: 4096, 99: 8192},
}

dsw2 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.241",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "DSW2",
    "etherchannel": {
        "group": 1,
        "protocol": "lacp",
        "mode": "active",
        "interfaces": ["Ethernet0/0", "Ethernet0/1"],
        "allowed_vlans": [10, 20, 99],
    },
    "vlans": {10: "USERS", 20: "SERVERS", 99: "MANAGEMENT"},
    "vlans_priorities": {10: 8192, 20: 8192, 99: 4096},
}
results = []
devices = [dsw1, dsw2]
# switches = [dsw1, dsw2]
# routers = [r1]
error_keywords = [
    "Invalid input",
    "Incomplete command",
    "Error",
    "Aborted",
    "Failed",
    "Command rejected",
]
expected_roots = {
    10: "DSW1",
    20: "DSW1",
    99: "DSW2",
}
actual_roots = {}
deploy_statuses = []


def save_configurations(deploy_status, roots_status, devices):
    print(
        """
SAVING
------------------------------------------------------------
    """
    )
    if deploy_status == "SUCCESS" and roots_status == "SUCCESS":
        print("[+] Everything's gone well. I can save run config")
        for device in devices:
            dev_args = device.copy()
            device_name = dev_args.pop("name", dev_args["host"])
            etherchannel = dev_args.pop("etherchannel")
            vlans = dev_args.pop("vlans")
            vlans_priorities = dev_args.pop("vlans_priorities")
            print(
                f"""
================================================================
{device_name}
================================================================
    """
            )
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print("[+] Connection established")
                net_connect.save_config()
                print("[+] Configs saved")
    else:
        print("[+] Device didn't go through verification. Saving rejected")


def stp_discovery(device_name, net_connect, etherchannel):
    print(
        f"""
================================================================
{device_name} — STP DISCOVERY
================================================================
    """
    )
    vlans = etherchannel["allowed_vlans"]
    for vlan in vlans:
        print(f"---------------- VLAN {vlan} ----------------")
        stp_output = net_connect.send_command(f"show spanning-tree vlan {vlan}")
        print(stp_output)


def stp_config_generator(device_name, vlans_priorities):
    print(
        f"""
{device_name}
------------------------------------------------------------
    """
    )
    stp_commands = []
    for vlan, priority in vlans_priorities.items():
        stp_commands.append(f"spanning-tree vlan {vlan} priority {priority}")
    print(f"Generated {len(stp_commands)} commands")
    return stp_commands


def stp_deployer(device_name, net_connect, error_keywords, stp_commands):
    print(
        f"""
{device_name}
------------------------------------------------------------
    """
    )
    stp_configs = net_connect.send_config_set(stp_commands)
    if any(error in stp_configs for error in error_keywords):
        print("[-] Pitifully it's not possible to deploy configs due to error/errors")
        stp_deploy_status = "FAILED"
        for error in error_keywords:
            if error in stp_configs:
                print(f"[!]It can't be deployed due to {error}")
    else:
        print("[+] Your configs successfully deployed")
        stp_deploy_status = "SUCCESS"
    return stp_deploy_status


def stp_verifier(expected_roots, actual_roots):
    if expected_roots == actual_roots:
        print("[+] Actual roots satisfied with expected")
        roots_status = "SUCCESS"
    else:
        print("[-] Actual roots not satisfied with expected")
        roots_status = "FAILED"
    print(
        """
VLAN	Expected root  Actual root	Result
----------------------------------------------
    """
    )
    try:
        for vlan in expected_roots:
            exp = expected_roots[vlan]
            act = actual_roots[vlan]
            if exp == act:
                status = "SUCCESS"
            else:
                status = "FAILED"
            print(f"{vlan:>4}{exp:>12}{act:>15}{status:>15}")
    except KeyError:
        print("{:^40}".format("#######NO DATA#######"))
    return roots_status


def which_bridge_is_root(device_name, net_connect, etherchannel):
    vlans = etherchannel["allowed_vlans"]
    # stp = {
    #    "expected_roots": {
    #        10: "DSW1",
    #        20: "DSW1",
    #        99: "DSW2",
    #    }
    # }
    # stp_actual = {"actual_roots": {}}

    for vlan in vlans:
        bridge_output = net_connect.send_command(
            f"show spanning-tree vlan {vlan} | i bridge"
        )
        if bridge_output:
            print(f"{device_name} is root bridge for vlan {vlan}")
            actual_roots.update({vlan: device_name})
        else:
            print(f"{device_name} is not root bridge for vlan {vlan}")


for device in devices:
    dev_args = device.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    etherchannel = dev_args.pop("etherchannel")
    vlans = dev_args.pop("vlans")
    vlans_priorities = dev_args.pop("vlans_priorities")
    stp_commands = stp_config_generator(device_name, vlans_priorities)
    print(f"Connecting to {device_name}....")
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            stp_deploy_status = stp_deployer(
                device_name, net_connect, error_keywords, stp_commands
            )
            which_bridge_is_root(device_name, net_connect, etherchannel)
            # stp_discovery(device_name, net_connect, etherchannel)
            deploy_statuses.append(stp_deploy_status)

    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")
        continue

    except NetmikoTimeoutException as e:

        print(f"{device_name} → authentication failed {str(e)}")
        continue

    except ConnectionException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")
        continue

roots_status = stp_verifier(expected_roots, actual_roots)
# print(deploy_statuses)
# print(len(deploy_statuses))
if all(status == "SUCCESS" for status in deploy_statuses) and len(
    deploy_statuses
) == len(devices):
    deploy_status = "SUCCESS"
else:
    deploy_status = "FAILED"

try:
    save_status = save_configurations(deploy_status, roots_status, devices)
except NameError:
    print("[-] not enough data to go through save verificaton")
# stp_verifier(devices, stp)
# final_reporter(results)
