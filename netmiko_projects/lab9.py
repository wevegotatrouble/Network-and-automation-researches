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
}
results = []
devices = [dsw1, dsw2]
error_keywords = [
    "Invalid input",
    "Incomplete command",
    "Error",
    "Aborted",
    "Failed",
    "Command rejected",
]


def vlan_generator(device):
    vlan_commands = []
    command_counter = 0
    for vlan, name in device["vlans"].items():
        vlan_commands.append(f"vlan {vlan}")
        vlan_commands.append(f"name {name}")
        command_counter += 2
    print(f"[+] VLAN commands generated: {command_counter}")
    return vlan_commands


def etherchannel_generator(device):

    etherchannel = device["etherchannel"]
    etherchannel_commands = []
    command_counter = 0
    allowed_vlans = etherchannel["allowed_vlans"]
    for interface in etherchannel["interfaces"]:
        etherchannel_commands.append(f"interface {interface}")
        etherchannel_commands.append("switchport trunk encapsulation dot1q")
        etherchannel_commands.append("switchport mode trunk")
        etherchannel_commands.append(
            f"switchport trunk allowed vlan {','.join(map(str, allowed_vlans))}"
        )
        etherchannel_commands.append(
            f"channel-group {etherchannel['group']} mode {etherchannel['mode']}"
        )
        etherchannel_commands.append("exit")
        command_counter += 6
    etherchannel_commands.append("interface Port-channel1")
    etherchannel_commands.append("switchport trunk encapsulation dot1q")
    etherchannel_commands.append("switchport mode trunk")
    etherchannel_commands.append(
        f"switchport trunk allowed vlan {','.join(map(str, allowed_vlans))}"
    )
    etherchannel_commands.append("exit")
    command_counter += 5
    print(f"[+] Etherchannel commands generated: {command_counter}")
    return etherchannel_commands


def configuration_deployer(net_connect, device_name, error_keywords, commands):
    if any("channel-group" in command for command in commands):
        print(
            f"""
================================================================
{device_name}
================================================================
    """
        )
        net_connect.enable()
        print("[+] Connection established")
        make_confs = net_connect.send_config_set(commands)
        if any(error in make_confs for error in error_keywords):
            print("[-] EtherChannel configuration not deployed")
            deploying_status = "FAILED"
            for error in error_keywords:
                if error in make_confs:
                    print(f"[!] Your error is {error} !!!!!!!")
        else:
            print("[+] EtherChannel configs deployed")
            deploying_status = "SUCCESS"

    else:
        print(
            f"""
================================================================
{device_name}
================================================================
    """
        )
        net_connect.enable()
        print("[+] Connection established")
        make_confs = net_connect.send_config_set(commands)
        if any(error in make_confs for error in error_keywords):
            print("[-] VLAN configs aren't deployed")
            deploying_status = "FAILED"
            for error in error_keywords:
                if error in make_confs:
                    print(f"[!] Your error is {error} !!!!!!!")
        else:
            print("[+] VLAN configuration deployed")
            deploying_status = "SUCCESS"

    return deploying_status


def vlan_verifier(net_connect, device_name, vlans):
    print(
        f"""
================================================================
{device_name}
================================================================
    """
    )
    net_connect.enable()
    vlan_output = net_connect.send_command("show vlan brief").splitlines()[4:]
    if all(
        any(str(vlan) in vlan_line and name in vlan_line for vlan_line in vlan_output)
        for vlan, name in vlans.items()
    ):
        print("[+] VLANs successfully verified")
        vlan_verification_status = "SUCCESS"
    else:
        print("[-] VLANs not verified")
        vlan_verification_status = "FALED"

    return vlan_verification_status


def etherchannel_verifier(net_connect, device_name, etherchannel):
    print(
        f"""
================================================================
{device_name}
================================================================
    """
    )
    net_connect.enable()
    etherchannel_output = net_connect.send_command(
        "show etherchannel summary"
    ).splitlines()[17:]
    if any(
        str(etherchannel["protocol"].upper()) in line for line in etherchannel_output
    ):
        print("[+] Etherchannel successfully verified")
        etherchannel_verification_status = "SUCCESS"
    else:
        print("[-] Etherchannel not verified")
        etherchannel_verification_status = "FALED"

    return etherchannel_verification_status


def trunk_verifier(net_connect, device_name, etherchannel):
    print(
        f"""
================================================================
{device_name}
================================================================
    """
    )
    vlans_list = etherchannel["allowed_vlans"]
    allowed_vlans_var = f"{','.join(map(str, vlans_list))}"
    net_connect.enable()
    trunk_output = net_connect.send_command(
        "show interfaces trunk | i Po1"
    ).splitlines()[1:]
    if any(str(allowed_vlans_var) in line for line in trunk_output):
        print("[+] Trunk Status successfully verified on interface Po1")
        trunk_verification_status = "SUCCESS"
    else:
        print("[-] Trunk Status not verified on interface Po1")
        trunk_verification_status = "FALED"

    return trunk_verification_status


def save_configurations(
    net_connect,
    device_name,
    vlan_status,
    etherchannel_status,
    etherchannel_verification_status,
    vlan_verification_status,
    trunk_verification_status,
):
    print(
        f"""
================================================================
{device_name}
================================================================
    """
    )
    statuses = [
        vlan_status,
        etherchannel_status,
        etherchannel_verification_status,
        vlan_verification_status,
        trunk_verification_status,
    ]
    if all(status == "SUCCESS" for status in statuses):
        print("[+] Everything's gone well. I can save run config")
        net_connect.enable()
        print("[+] Connection established")
        net_connect.save_config()
        print("[+] Configs saved")
        save_status = "SUCCESS"
    else:
        print("[+] Device didn't go through verification. Saving rejected")
        save_status = "FAILED"

    return save_status


def final_reporter(results):
    devices_success = 0
    devices_failed = 0
    print(
        """
=================================================================================
                                FINAL SUMMARY                   
=================================================================================

Device   VLAN Deploy   EC Deploy   VLAN Verify   EC Verify   Trunk Status   Save
---------------------------------------------------------------------------------

    """
    )
    for result in results:
        if result["Save Status"] == "SUCCESS":
            devices_success += 1
        else:
            devices_failed += 1
        print(
            f"{result["Device"]:<8}{result["VLAN Deploy"]:^12}{result["EC Deploy"]:>12}{result["VLAN Verify"]:>12}{result["EC Verify"]:>12}{result["Trunk"]:>12}{result["Save Status"]:>12}"
        )

    print(
        f"""
---------------------------------------------------------------------------------
Devices successfull:    {devices_success}
Devices failed:         {devices_failed}

    """
    )

    if devices_failed > 0:
        print(
            """
RESULT LAB 9: COMPLETED WITH ERRORS 
==================================================================================
        """
        )
    else:
        print(
            """
RESULT LAB 9: COMPLETED SUCCESSFULLY
==================================================================================
        """
        )


def check_before_deploying(net_connect):
    commands = """
show cdp neighbors
show interfaces status
show etherchannel summary
show vlan brief
    """
    commands_list = commands.splitlines()
    for command in commands_list:
        output = net_connect.send_command(command)
        print(output)


for device in devices:
    print(device["name"])
    vlan_commands = vlan_generator(device)
    etherchannel_commands = etherchannel_generator(device)
    dev_args = device.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    etherchannel = dev_args.pop("etherchannel")
    vlans = dev_args.pop("vlans")
    print(f"Connecting to {device_name}....")
    try:
        with ConnectHandler(**dev_args) as net_connect:
            vlan_status = configuration_deployer(
                net_connect, device_name, error_keywords, vlan_commands
            )
            etherchannel_status = configuration_deployer(
                net_connect, device_name, error_keywords, etherchannel_commands
            )
            vlan_verification_status = vlan_verifier(net_connect, device_name, vlans)
            etherchannel_verification_status = etherchannel_verifier(
                net_connect, device_name, etherchannel
            )
            trunk_verification_status = trunk_verifier(
                net_connect, device_name, etherchannel
            )
            try:
                save_status = save_configurations(
                    net_connect,
                    device_name,
                    vlan_status,
                    etherchannel_status,
                    etherchannel_verification_status,
                    vlan_verification_status,
                    trunk_verification_status,
                )
            except NameError:
                print(
                    f"[-] not enough data to go through save verificaton for {device_name}"
                )
                save_status = "FAILED"
                result = {
                    "Device": device_name,
                    "VLAN Deploy": "FAILED",
                    "VLAN Verify": "FAILED",
                    "EC Verify": "FAILED",
                    "Trunk": "FAILED",
                    "Save Status": "FAILED",
                }

                results.append(result)

            result = {
                "Device": device_name,
                "VLAN Deploy": vlan_status,
                "EC Deploy": etherchannel_status,
                "VLAN Verify": vlan_verification_status,
                "EC Verify": etherchannel_verification_status,
                "Trunk": trunk_verification_status,
                "Save Status": save_status,
            }

            results.append(result)

    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")

        result = {
            "Device": device_name,
            "VLAN Deploy": "FAILED",
            "EC Deploy": "FAILED",
            "VLAN Verify": "FAILED",
            "EC Verify": "FAILED",
            "Trunk": "FAILED",
            "Save Status": "FAILED",
        }

        results.append(result)

        continue

    except NetmikoTimeoutException as e:

        print(f"{device_name} → authentication failed {str(e)}")

        result = {
            "Device": device_name,
            "VLAN Deploy": "FAILED",
            "EC Deploy": "FAILED",
            "VLAN Verify": "FAILED",
            "EC Verify": "FAILED",
            "Trunk": "FAILED",
            "Save Status": "FAILED",
        }

        results.append(result)

        continue

    except ConnectionException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")

        result = {
            "Device": device_name,
            "VLAN Deploy": "FAILED",
            "EC Deploy": "FAILED",
            "VLAN Verify": "FAILED",
            "EC Verify": "FAILED",
            "Trunk": "FAILED",
            "Save Status": "FAILED",
        }

        results.append(result)

        continue

final_reporter(results)
