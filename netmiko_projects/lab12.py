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
    "interfaces": {
        "GigabitEthernet0/0.10": {
            "encapsulation": "dot1q",
            "ip address": "172.16.10.2",
            "subnet mask": "255.255.255.0",
            "vlan": 10,
            "ospf process": 10,
            "area": 0,
            "standby_priority": 110,
            "standby_group": 10,
            "virtual_ip": "172.16.10.1",
            "state": "Active",
            "takeover": False,
        },
        "GigabitEthernet0/0.20": {
            "encapsulation": "dot1q",
            "ip address": "172.16.20.2",
            "subnet mask": "255.255.255.0",
            "vlan": 20,
            "ospf process": 10,
            "area": 0,
            "standby_priority": 110,
            "standby_group": 20,
            "virtual_ip": "172.16.20.1",
            "state": "Active",
            "takeover": False,
        },
        "GigabitEthernet0/0.99": {
            "encapsulation": "dot1q",
            "ip address": "172.16.99.2",
            "subnet mask": "255.255.255.0",
            "vlan": 99,
            "ospf process": 10,
            "area": 0,
            "standby_priority": 90,
            "standby_group": 99,
            "virtual_ip": "172.16.99.1",
            "state": "Standby",
            "takeover": True,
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
        "GigabitEthernet0/0.10": {
            "encapsulation": "dot1q",
            "ip address": "172.16.10.3",
            "subnet mask": "255.255.255.0",
            "vlan": 10,
            "ospf process": 10,
            "area": 0,
            "standby_priority": 90,
            "standby_group": 10,
            "virtual_ip": "172.16.10.1",
            "state": "Standby",
            "takeover": True,
        },
        "GigabitEthernet0/0.20": {
            "encapsulation": "dot1q",
            "ip address": "172.16.20.3",
            "subnet mask": "255.255.255.0",
            "vlan": 20,
            "ospf process": 10,
            "area": 0,
            "standby_priority": 90,
            "standby_group": 20,
            "virtual_ip": "172.16.20.1",
            "state": "Standby",
            "takeover": True,
        },
        "GigabitEthernet0/0.99": {
            "encapsulation": "dot1q",
            "ip address": "172.16.99.3",
            "subnet mask": "255.255.255.0",
            "vlan": 99,
            "ospf process": 10,
            "area": 0,
            "standby_priority": 110,
            "standby_group": 99,
            "virtual_ip": "172.16.99.1",
            "state": "Active",
            "takeover": False,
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
}

dsw1 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.169",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "DSW1",
    "roas": {"Et1/0": "10,20,99", "Po1": "10,20,99"},
    "interfaces": {
        "Vlan 10": {
            "ip address": "172.16.10.11",
            "subnet mask": "255.255.255.0",
            "vlan": 10,
            "ospf process": 10,
            "area": 0,
        },
    },
}

dsw2 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.241",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "DSW2",
    "roas": {"Et1/0": "10,20,99", "Po1": "10,20,99"},
    "interfaces": {
        "Vlan 20": {
            "ip address": "172.16.20.11",
            "subnet mask": "255.255.255.0",
            "vlan": 20,
            "ospf process": 10,
            "area": 0,
        },
    },
}
results = []
routers = [r1, r2, r3]
switches = [dsw1, dsw2]
devices = [r1, r2, dsw1, dsw2]
hsrp_configured_routers = [r1, r2]
expected_networks = ["172.16.10.0", "172.16.20.0", "172.16.99.0"]
check_ip_from_dsw1 = [
    "172.16.10.3",
    "172.16.20.3",
    "172.16.99.3",
    "172.16.10.1",
    "172.16.20.1",
    "172.16.99.1",
    "172.16.20.11",
]

check_ip_from_dsw2 = [
    "172.16.10.2",
    "172.16.20.2",
    "172.16.99.2",
    "172.16.10.1",
    "172.16.20.1",
    "172.16.99.1",
    "172.16.10.11",
]
error_keywords = [
    "Invalid input",
    "Incomplete command",
    "Error",
    "Aborted",
    "Failed",
    "Command rejected",
]


def save_configurations(status_list, devices):
    print(
        """
SAVING
------------------------------------------------------------
    """
    )
    if all(status == "SUCCESS" for status in status_list) and len(status_list) == 9:
        print("[+] Everything's gone well. I can save run config")
        for device in devices:
            dev_args = device.copy()
            device_name = dev_args.pop("name", dev_args["host"])
            if "roas" in dev_args:
                roas = dev_args.pop("roas")
            if "interfaces" in dev_args:
                interfaces = dev_args.pop("interfaces")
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
        print("[-] Device didn't go through verification. Saving rejected")


def check_trunk(devices):
    trunk_list_status = []
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        if "roas" in dev_args:
            roas = dev_args.pop("roas")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
    """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                for interface, vlans in roas.items():
                    output = net_connect.send_command("show interfaces trunk")
                    output_lines = output.splitlines()
                    index_allowed = output_lines.index(
                        "Port        Vlans allowed on trunk"
                    )
                    # index_allowed += 1
                    index_active = output_lines.index(
                        "Port        Vlans allowed and active in management domain"
                    )
                    # index_active += 1
                    index_forwarding = output_lines.index(
                        "Port        Vlans in spanning tree forwarding state and not pruned"
                    )
                    # index_forwarding += 1
                    if output:
                        trunk_list_status.append("SUCCESS")
                    else:
                        trunk_list_status.append("FAILED")

                    if any(
                        interface in line and "trunk" in line for line in output_lines
                    ):
                        print(f"[+] interface {interface} trunking")
                        trunk_list_status.append("SUCCESS")
                    else:
                        print(f"[-] interface {interface} is not trunking")
                        trunk_list_status.append("FAILED")

                    if any(
                        interface in line and vlans in line
                        for line in output_lines[index_allowed:index_active]
                    ):
                        print(f"[+] VLANs {vlans} are allowed")
                        trunk_list_status.append("SUCCESS")
                    else:
                        print(f"[-] VLANs {vlans} aren't allowed")
                        trunk_list_status.append("FAILED")

                    if any(
                        interface in line and vlans in line
                        for line in output_lines[index_active:index_forwarding]
                    ):
                        print(f"[+] VLANs {vlans} are active")
                        trunk_list_status.append("SUCCESS")
                    else:
                        print(f"[-] VLANs {vlans} aren't active")
                        trunk_list_status.append("FAILED")

                    if any(
                        interface in line and vlans in line
                        for line in output_lines[index_forwarding:]
                    ):
                        print(f"[+] VLANs {vlans} are forwarding")
                        trunk_list_status.append("SUCCESS")
                    else:
                        print(f"[-] VLANs {vlans} aren't forwarding")
                        trunk_list_status.append("FAILED")

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")

        except NetmikoTimeoutException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} → authentication failed {str(e)}")

        except ConnectionException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")

    if (
        all(status == "SUCCESS" for status in trunk_list_status)
        and len(trunk_list_status) == 20
    ):
        print("[+] The trunk is configured correctly")
        trunk_status = "SUCCESS"
    else:
        print("[-] Something wrong with trunk")
        trunk_status = "FAILED"
    return trunk_status


def router_checker(devices):
    check_commands = [
        "show ip int br",
        "show run interface GigabitEthernet0/0",
        "show ip route",
        "show interface GigabitEthernet0/0",
    ]
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                for command in check_commands:
                    output = net_connect.send_command(command)
                    print(output)

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")

        except NetmikoTimeoutException as e:

            print(f"{device_name} → authentication failed {str(e)}")

        except ConnectionException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")


def switch_checker(devices):
    check_commands = [
        "show vlan brief",
        "show interfaces trunk",
        "show etherchannel summary",
        "show interfaces Ethernet1/0 switchport",
    ]
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "roas" in dev_args:
            roas = dev_args.pop("roas")
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                for command in check_commands:
                    output = net_connect.send_command(command)
                    print(output)

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")

        except NetmikoTimeoutException as e:

            print(f"{device_name} → authentication failed {str(e)}")

        except ConnectionException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")


def configure_dsw2(dsw2, error_keywords):
    deployings = []
    dev_args = dsw2.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    if "interfaces" in dev_args:
        interfaces = dev_args.pop("interfaces")
    if "roas" in dev_args:
        roas = dev_args.pop("roas")
    print(
        f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
    """
    )
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print(f"[+] Conncection established for {device_name}")
            for interface, vlans in roas.items():
                commands = [
                    f"interface {interface}",
                    "switchport mode trunk",
                    "switchport trunk encapsulation dot1q",
                    f"switchport trunk allowed vlan {vlans}",
                ]
                make_confs = net_connect.send_config_set(commands)
                if any(error in make_confs for error in error_keywords):
                    print("[-] Configs aren't deployed")
                    deployings.append("FAILED")
                    for error in error_keywords:
                        if error in make_confs:
                            print(f"[!] Your error is {error} !!!!!!!")
                else:
                    print("[+] Your configs are deployed")
                    deployings.append("SUCCESS")
                    net_connect.save_config()
                    print(f"[+] Saved configs for {device_name}")

    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")

    except NetmikoTimeoutException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} → authentication failed {str(e)}")

    except ConnectionException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")

    if all(deploying == "SUCCESS" for deploying in deployings):
        print("[+] Your configs deployed")
        deploying_status = "SUCCESS"
    else:
        print("[-] You've got an issue with deploying")
        deploying_status = "FAILED"
    return deploying_status


def wildcard_conversion(subnet):
    wildcard = []
    for octet in subnet.split("."):
        component = 255 - int(octet)
        wildcard.append(str(component))
    wildcard = ".".join(wildcard)
    return wildcard


def hsrp_deployer(devices, error_keywords):
    deployings = []
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                deploy_configs = []
                for interface, settings in interfaces.items():
                    deploy_configs.append(f"interface {interface}")
                    deploy_configs.append("standby version 2")
                    deploy_configs.append(
                        f"standby {settings['standby_group']} ip {settings['virtual_ip']}"
                    )
                    deploy_configs.append(
                        f"standby {settings['standby_group']} priority {settings['standby_priority']}"
                    )
                    deploy_configs.append(
                        f"standby {settings['standby_group']} preempt"
                    )
                    print(
                        f"[+] HSRP configs for standby group {settings['standby_group']} generated"
                    )
                make_confs = net_connect.send_config_set(deploy_configs)
                if any(error in make_confs for error in error_keywords):
                    print("[-] Configs aren't deployed")
                    deployings.append("FAILED")
                    for error in error_keywords:
                        if error in make_confs:
                            print(f"[!] Your error is {error} !!!!!!!")
                else:
                    print("[+] Your configs are deployed")
                    deployings.append("SUCCESS")

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")

        except NetmikoTimeoutException as e:

            print(f"{device_name} → authentication failed {str(e)}")

        except ConnectionException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")

    if all(deploying == "SUCCESS" for deploying in deployings):
        print("[+] Your configs deployed")
        hsrp_deploying_status = "SUCCESS"
    else:
        print("[-] You've got an issue with deploying")
        hsrp_deploying_status = "FAILED"
    return hsrp_deploying_status


def switches_ip_ospf_deployer(devices, error_keywords):
    deployings = []
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        if "roas" in dev_args:
            roas = dev_args.pop("roas")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                deploy_configs = []
                for interface, settings in interfaces.items():
                    wilcard_mask = wildcard_conversion(settings["subnet mask"])
                    deploy_configs.append(f"interface {interface}")
                    deploy_configs.append(
                        f"ip address {settings["ip address"]} {settings["subnet mask"]}"
                    )
                    deploy_configs.append("no shutdown")
                    deploy_configs.append(f"router ospf {settings["ospf process"]}")
                    deploy_configs.append(
                        f"network {settings["ip address"]} {wilcard_mask} area {settings["area"]}"
                    )
                    print(f"[+] Configs for interface {interface} generated")
                make_confs = net_connect.send_config_set(deploy_configs)
                if any(error in make_confs for error in error_keywords):
                    print("[-] Configs aren't deployed")
                    deployings.append("FAILED")
                    for error in error_keywords:
                        if error in make_confs:
                            print(f"[!] Your error is {error} !!!!!!!")
                else:
                    print("[+] Your configs are deployed")
                    deployings.append("SUCCESS")

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")

        except NetmikoTimeoutException as e:

            print(f"{device_name} → authentication failed {str(e)}")

        except ConnectionException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")

    if all(deploying == "SUCCESS" for deploying in deployings):
        print("[+] Your configs deployed")
        switch_ip_ospf_deploying_status = "SUCCESS"
    else:
        print("[-] You've got an issue with deploying")
        switch_ip_ospf_deploying_status = "FAILED"
    return switch_ip_ospf_deploying_status


def router_ip_ospf_deployer(devices, error_keywords):
    deployings = []
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                deploy_configs = []
                for interface, settings in interfaces.items():
                    wilcard_mask = wildcard_conversion(settings["subnet mask"])
                    deploy_configs.append(f"interface {interface}")
                    deploy_configs.append(
                        f"encapsulation {settings["encapsulation"]} {settings["vlan"]}"
                    )
                    deploy_configs.append(
                        f"ip address {settings["ip address"]} {settings["subnet mask"]}"
                    )
                    deploy_configs.append(f"router ospf {settings["ospf process"]}")
                    deploy_configs.append(
                        f"network {settings["ip address"]} {wilcard_mask} area {settings["area"]}"
                    )
                    print(f"[+] Configs for interface {interface} generated")
                make_confs = net_connect.send_config_set(deploy_configs)
                if any(error in make_confs for error in error_keywords):
                    print("[-] Configs aren't deployed")
                    deployings.append("FAILED")
                    for error in error_keywords:
                        if error in make_confs:
                            print(f"[!] Your error is {error} !!!!!!!")
                else:
                    print("[+] Your configs are deployed")
                    deployings.append("SUCCESS")

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")

        except NetmikoTimeoutException as e:

            print(f"{device_name} → authentication failed {str(e)}")

        except ConnectionException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")

    if all(deploying == "SUCCESS" for deploying in deployings):
        print("[+] Your configs deployed")
        router_ip_ospf_deploying_status = "SUCCESS"
    else:
        print("[-] You've got an issue with deploying")
        router_ip_ospf_deploying_status = "FAILED"
    return router_ip_ospf_deploying_status


def ping_checker(devices):
    status_list = []
    condtions_counter_checker = 0
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        if "roas" in dev_args:
            roas = dev_args.pop("roas")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                if device_name == "DSW1":
                    for node in check_ip_from_dsw1:
                        ping_output = net_connect.send_command(
                            f"ping {node}", read_timeout=20
                        )
                        if ping_output:
                            print(
                                f"[+] Ping packet to {node} succesfully reached from {device_name}"
                            )
                            condtions_counter_checker += 1
                            status_list.append("SUCCESS")
                        else:
                            print(
                                f"[-] Ping packet to {node} not reached from {device_name}"
                            )
                            status_list.append("FAILED")
                            condtions_counter_checker += 1
                else:
                    for node in check_ip_from_dsw2:
                        ping_output = net_connect.send_command(
                            f"ping {node}", read_timeout=20
                        )
                        if ping_output:
                            print(
                                f"[+] Ping packet to {node} succesfully reached from {device_name}"
                            )
                            condtions_counter_checker += 1
                            status_list.append("SUCCESS")
                        else:
                            print(
                                f"[-] Ping packet to {node} not reached from {device_name}"
                            )
                            condtions_counter_checker += 1
                            status_list.append("FAILED")

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")

        except NetmikoTimeoutException as e:

            print(f"{device_name} → authentication failed {str(e)}")

        except ConnectionException as e:

            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")

    if all(status == "SUCCESS" for status in status_list):
        print("[+] All your nodes successfully pinged")
        ping_status = "SUCCESS"
    else:
        print("[-] We cannot reach all nodes")
        ping_status = "FAILED"
    return ping_status


def check_existing_vlans(dsw1):
    vlans_exist_list = []
    dev_args = dsw1.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    if "interfaces" in dev_args:
        interfaces = dev_args.pop("interfaces")
    vlans = dev_args.pop("vlans")
    roas = dev_args.pop("roas")
    print(
        f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
    """
    )
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print(f"[+] Conncection established for {device_name}")
            for vlan, name in vlans.items():
                output = net_connect.send_command(
                    f"show vlan brief | s {vlan} | i {name}"
                )
                if output:
                    print(f"[+] VLAN {vlan}: {name} exists")
                    vlans_exist_list.append("SUCCESS")
                else:
                    print(f"[-] VLAN {vlan}: {name} doesn't exist")
                    vlans_exist_list.append("FAILED")

    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")

    except NetmikoTimeoutException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} → authentication failed {str(e)}")

    except ConnectionException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")

    if all(vlans_status == "SUCCESS" for vlans_status in vlans_exist_list) and len(
        vlans_exist_list
    ) == len(vlans):
        vlans_status = "SUCCESS"
    else:
        vlans_status = "FAILED"
    return vlans_status


def dsw1_checker(dsw1):
    check_commands = ["show run | section int Vlan", "show run int Ethernet3/3"]
    dev_args = dsw1.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    if "interfaces" in dev_args:
        interfaces = dev_args.pop("interfaces")
    vlans = dev_args.pop("vlans")
    roas = dev_args.pop("roas")
    print(
        f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
    """
    )
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print(f"[+] Conncection established for {device_name}")
            for command in check_commands:
                output = net_connect.send_command(command)
                print(output)

    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")

    except NetmikoTimeoutException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} → authentication failed {str(e)}")

    except ConnectionException as e:

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")


def hsrp_takeover(routers):
    status_list = []
    condtions_counter_checker = 0
    for router in routers:
        dev_args = router.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
---------------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                for interface, settings in interfaces.items():
                    hsrp_output = net_connect.send_command(f"show standby  {interface}")
                    time.sleep(1)
                    if hsrp_output:
                        time.sleep(1)
                        print(f"[+] Your interface {interface} exists in HSPR configs")
                        status_list.append("SUCCESS")
                        condtions_counter_checker += 1
                        if settings["takeover"] is True:
                            if any(
                                "State is Active" in line
                                for line in hsrp_output.splitlines()
                            ):
                                print(
                                    f"[+] Router {device_name} is actual takeover for standby group {settings['standby_group']}"
                                )
                                status_list.append("SUCCESS")
                                condtions_counter_checker += 1
                            else:
                                print(
                                    f"[-] Router {device_name} failed takeover test for standby group {settings['standby_group']}"
                                )
                                status_list.append("FAILED")
                                condtions_counter_checker += 1
                    else:
                        print(
                            f"[?] Cannot find your interface {interface} in HSRP configs for {router["name"]}"
                        )
                        print("[!] Please wait for 5 seconds")
                        time.sleep(5)
                        hsrp_output = net_connect.send_command(
                            f"show standby {interface}"
                        )
                        time.sleep(1)
                        if hsrp_output:
                            time.sleep(1)
                            print(
                                f"[+] Your interface {interface} exists in HSRP configs"
                            )
                            status_list.append("SUCCESS")
                            condtions_counter_checker += 1
                            if settings["takeover"] is True:

                                if any(
                                    "State is Active" in line
                                    for line in hsrp_output.splitlines()
                                ):
                                    print(
                                        f"[+] Router {device_name} is actual takeover for standby group {settings['standby_group']}"
                                    )
                                    status_list.append("SUCCESS")
                                    condtions_counter_checker += 1
                                else:
                                    print(
                                        f"[-] Router {device_name} failed takeover test for standby group {settings['standby_group']}"
                                    )
                                    status_list.append("FAILED")
                                    condtions_counter_checker += 1

                        else:
                            print(
                                f"[-] Your interface {interface} doesn't exist in HSRP configs"
                            )
                            status_list.append("FAILED")
                            condtions_counter_checker += 2

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 24

        except NetmikoTimeoutException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 24

        except ConnectionException as e:
            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")
            condtions_counter_checker += 24

    if (
        all(status == "SUCCESS" for status in status_list)
        and len(status_list) == condtions_counter_checker
    ):
        hsrp_takeover_status = "SUCCESS"
        print("[+] HSRP PASSED")
    else:
        hsrp_takeover_status = "FAILED"
        print("[-] HSRP FAILED")
    return hsrp_takeover_status


def hsrp_verifier(routers):
    status_list = []
    condtions_counter_checker = 0
    for router in routers:
        dev_args = router.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
---------------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                for interface, settings in interfaces.items():
                    hsrp_output = net_connect.send_command(f"show standby  {interface}")
                    time.sleep(1)
                    if hsrp_output:
                        time.sleep(1)
                        print(f"[+] Your interface {interface} exists in HSPR configs")
                        status_list.append("SUCCESS")
                        condtions_counter_checker += 1
                    else:
                        print(
                            f"[?] Cannot find your interface {interface} in HSRP configs for {router["name"]}"
                        )
                        print("[!] Please wait for 5 seconds")
                        time.sleep(5)
                        hsrp_output = net_connect.send_command(
                            f"show standby {interface}"
                        )
                        time.sleep(1)
                        if hsrp_output:
                            time.sleep(1)
                            print(
                                f"[+] Your interface {interface} exists in HSRP configs"
                            )
                            status_list.append("SUCCESS")
                            condtions_counter_checker += 1
                        else:
                            print(
                                f"[-] Your interface {interface} doesn't exist in HSRP configs"
                            )
                            status_list.append("FAILED")
                            condtions_counter_checker += 1

                    if any(
                        f"State is {settings['state']}" in line
                        for line in hsrp_output.splitlines()
                    ):
                        print(
                            f"[+] Standby group {settings['standby_group']} state for interface {interface} is correct"
                        )
                        status_list.append("SUCCESS")
                        condtions_counter_checker += 1
                    else:
                        print(
                            f"[-] Standby group {settings['standby_group']} state for interface {interface} is false"
                        )
                        status_list.append("FAILED")
                        condtions_counter_checker += 1

                    if any(
                        f" Virtual IP address is {settings['virtual_ip']}" in line
                        for line in hsrp_output.splitlines()
                    ):
                        print(f"[+] Virtual IP:{settings['virtual_ip']} is correct")
                        status_list.append("SUCCESS")
                        condtions_counter_checker += 1
                    else:
                        print(f"[-] Your Virtual IP:{settings['virtual_ip']} is false")
                        status_list.append("FAILED")
                        condtions_counter_checker += 1

                    if any(
                        f"{interface } - Group {settings['standby_group']}" in line
                        for line in hsrp_output.splitlines()
                    ):
                        print(
                            f"[+] Standby Group:{settings['standby_group']} is correct for interface {interface}"
                        )
                        status_list.append("SUCCESS")
                        condtions_counter_checker += 1
                    else:
                        print(
                            f"[-] Standby Group:{settings['standby_group']} is false for interface {interface}"
                        )
                        status_list.append("FAILED")
                        condtions_counter_checker += 1

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 24

        except NetmikoTimeoutException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 24

        except ConnectionException as e:
            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")
            condtions_counter_checker += 24

    if (
        all(status == "SUCCESS" for status in status_list)
        and len(status_list) == condtions_counter_checker
    ):
        hsrp_status = "SUCCESS"
        print("[+] HSRP PASSED")
    else:
        hsrp_status = "FAILED"
        print("[-] HSRP FAILED")
    return hsrp_status


def routing_checker(routers, networks):
    status_list = []
    condtions_counter_checker = 0
    for router in routers:
        dev_args = router.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
---------------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                print(f"[+] Conncection established for {device_name}")
                for network in networks:
                    route_output = net_connect.send_command(
                        f"show ip route | i {network}"
                    )
                    time.sleep(1)
                    if route_output:
                        time.sleep(1)
                        print(f"[+] Your network {network} exists on the routing table")
                        print(
                            f"""
=====================================================================
{route_output}
=====================================================================
                        """
                        )
                        status_list.append("SUCCESS")
                        condtions_counter_checker += 1
                    else:
                        print(
                            f"[?] Cannot find your network {network} in routing table of the router {router["name"]}"
                        )
                        print("[!] Please wait for 5 seconds")
                        time.sleep(5)
                        route_output = net_connect.send_command(
                            f"show ip route | i {network}"
                        )
                        time.sleep(1)
                        if route_output:
                            time.sleep(1)
                            print(
                                f"[+] Your network {network} exists on the routing table"
                            )
                            print(
                                f"""
=====================================================================
{route_output}
=====================================================================
                            """
                            )
                            status_list.append("SUCCESS")
                            condtions_counter_checker += 1
                        else:
                            print(
                                f"[-] Your network {network} doesn't exist on the routing table"
                            )
                            status_list.append("FAILED")
                            condtions_counter_checker += 1

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 9

        except NetmikoTimeoutException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 9

        except ConnectionException as e:
            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")
            condtions_counter_checker += 9

    if (
        all(status == "SUCCESS" for status in status_list)
        and len(status_list) == condtions_counter_checker
    ):
        routing_table_status = "SUCCESS"
    else:
        routing_table_status = "FAILED"
    return routing_table_status


def hsrp_failure_simulator(devices, error_keywords):
    status_list = []
    condtions_counter_checker = 0
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                for interface, settings in interfaces.items():
                    if settings["state"] == "Active":
                        commands = [
                            f"interface {interface}",
                            "shutdown",
                        ]
                        make_confs = net_connect.send_config_set(commands)
                        if any(error in make_confs for error in error_keywords):
                            print("[-] Something wrong with config lines")
                            status_list.append("FAILED")
                            condtions_counter_checker += 1
                            for error in error_keywords:
                                if error in make_confs:
                                    print(f"[!] Your error is {error} !!!!!!!")
                        else:
                            print("[+] Your interface are shutdown for the test")
                            status_list.append("SUCCESS")
                            condtions_counter_checker += 1

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 2

        except NetmikoTimeoutException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 2

        except ConnectionException as e:
            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")
            condtions_counter_checker += 2

    print("[!] Wait 10 seconds before HSRP Verification")
    time.sleep(10)
    hsrp_status_1st_stage = hsrp_takeover(hsrp_configured_routers)
    if hsrp_status_1st_stage == "SUCCESS":
        print("[+] The first stage is HSRP verification is SUCCESS")
    else:
        print("[-] The first stage is HSRP verification is FAILED")

    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
        if "interfaces" in dev_args:
            interfaces = dev_args.pop("interfaces")
        print(
            f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
        """
        )
        try:
            with ConnectHandler(**dev_args) as net_connect:
                net_connect.enable()
                for interface, settings in interfaces.items():
                    if settings["state"] == "Active":
                        commands = [
                            f"interface {interface}",
                            "no shutdown",
                        ]
                        make_confs = net_connect.send_config_set(commands)
                        if any(error in make_confs for error in error_keywords):
                            print("[-] Something wrong with configs lines")
                            status_list.append("FAILED")
                            condtions_counter_checker += 1
                            for error in error_keywords:
                                if error in make_confs:
                                    print(f"[!] Your error is {error} !!!!!!!")
                        else:
                            print(
                                "[+] Your interfaces are successfully unshutdown for the test"
                            )
                            status_list.append("SUCCESS")
                            condtions_counter_checker += 1

        except NetmikoAuthenticationException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 2

        except NetmikoTimeoutException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 2

        except ConnectionException as e:
            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")
            condtions_counter_checker += 2

    print("[!] Wait 10 seconds before HSRP Verification")
    time.sleep(10)
    hsrp_status_2d_stage = hsrp_verifier(hsrp_configured_routers)
    if hsrp_status_2d_stage == "SUCCESS":
        print("[+] The second stage is HSRP verification is SUCCESS")
    else:
        print("[-] The second stage is HSRP verification is FAILED")

    if (
        all(status == "SUCCESS" for status in status_list)
        and len(status_list) == condtions_counter_checker
        and hsrp_status_1st_stage == "SUCCESS"
        and hsrp_status_2d_stage == "SUCCESS"
    ):
        print("[+] Failover test went well")
        failover_status = "SUCCESS"
    else:
        print("[-] Failover test failed")
        failover_status = "FAILED"
    return failover_status


def subinterfaces_ip_route_checker(r1):
    status_list = []
    condtions_counter_checker = 0
    dev_args = r1.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    interfaces = dev_args.pop("interfaces")
    print(
        f"""
Checking connection to the {device_name} . . . 
-----------------------------------------------
    """
    )
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print(f"[+] Conncection established for {device_name}")
            for interface, settings in interfaces.items():
                subinterfaces_output = net_connect.send_command(
                    f"show interfaces {interface}"
                )
                if subinterfaces_output:
                    print(f"[+] Your interface {interface} exists on the router")
                    print(
                        f"""
=====================================================================
{subinterfaces_output}
=====================================================================
                    """
                    )
                    status_list.append("SUCCESS")
                    condtions_counter_checker += 1
                else:
                    print(f"[-] Your interface {interface} doesn't exist on the router")
                    status_list.append("FAILED")
                    condtions_counter_checker += 1
                ip_output = net_connect.send_command(
                    f"show ip int br | i {settings["ip address"]}"
                )
                if ip_output:
                    print(
                        f"[+] Your ip {settings["ip address"]} exists on the interface {interface}"
                    )
                    print(
                        f"""
=====================================================================
{ip_output}
=====================================================================
                    """
                    )
                    status_list.append("SUCCESS")
                    condtions_counter_checker += 1
                else:
                    print(
                        f"[-] Your ip {settings["ip address"]} doesn't exist on the interface {interface}"
                    )
                    status_list.append("FAILED")
                    condtions_counter_checker += 1

    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")
        condtions_counter_checker += 4

    except NetmikoTimeoutException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")
        condtions_counter_checker += 4

    except ConnectionException as e:
        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")
        condtions_counter_checker += 4

    if (
        all(status == "SUCCESS" for status in status_list)
        and len(status_list) == condtions_counter_checker
    ):
        router_status = "SUCCESS"
    else:
        router_status = "FAILED"


# router_checker(routers)
# switch_checker(switches)
trunk_status = check_trunk(switches)
router_ip_deployer_status = router_ip_ospf_deployer(
    hsrp_configured_routers, error_keywords
)
hsrp_status = hsrp_deployer(hsrp_configured_routers, error_keywords)
switches_ip_deployer_status = switches_ip_ospf_deployer(switches, error_keywords)
ping_status = ping_checker(switches)
hsrp_verifier_status = hsrp_verifier(hsrp_configured_routers)
dsw2_config_status = configure_dsw2(dsw2, error_keywords)
failover_status = hsrp_failure_simulator(hsrp_configured_routers, error_keywords)
routing_status = routing_checker(routers, expected_networks)

status_safe_check_list = [
    trunk_status,
    router_ip_deployer_status,
    hsrp_status,
    routing_status,
    switches_ip_deployer_status,
    ping_status,
    hsrp_verifier_status,
    dsw2_config_status,
    failover_status,
]
save_configurations(status_safe_check_list, devices)
