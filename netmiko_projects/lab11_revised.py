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
            "ip address": "172.16.10.1",
            "subnet mask": "255.255.255.0",
            "vlan": 10,
            "ospf process": 10,
            "area": 0,
        },
        "GigabitEthernet0/0.20": {
            "encapsulation": "dot1q",
            "ip address": "172.16.20.1",
            "subnet mask": "255.255.255.0",
            "vlan": 20,
            "ospf process": 10,
            "area": 0,
        },
        "GigabitEthernet0/0.99": {
            "encapsulation": "dot1q",
            "ip address": "172.16.99.1",
            "subnet mask": "255.255.255.0",
            "vlan": 99,
            "ospf process": 10,
            "area": 0,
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
    "host": "192.168.122.172",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "DSW1",
    "vlans": {10: "USERS", 20: "SERVERS", 99: "MANAGEMENT"},
    "roas": {"Et1/0": "10,20,99", "Po1": "10,20,99"},
}

dsw2 = {
    "device_type": "cisco_ios",
    "host": "192.168.122.242",
    "username": "admin",
    "password": password,
    "secret": secret,
    "name": "DSW2",
    "vlans": {10: "USERS", 20: "SERVERS", 99: "MANAGEMENT"},
    "roas": {"Et1/0": "10,20,99", "Po1": "10,20,99"},
}
results = []
devices = [r1, dsw1]
error_keywords = [
    "Invalid input",
    "Incomplete command",
    "Error",
    "Aborted",
    "Failed",
    "Command rejected",
]
switches = [dsw1, dsw2]
ospf_check_routers = [r2, r3]
networks = ["172.16.10.0", "172.16.20.0", "172.16.99.0"]


def save_configurations(status_list, devices):
    print(
        """
SAVING
------------------------------------------------------------
    """
    )
    if all(status == "SUCCESS" for status in status_list) and len(status_list) == 6:
        print("[+] Everything's gone well. I can save run config")
        for device in devices:
            dev_args = device.copy()
            device_name = dev_args.pop("name", dev_args["host"])
            if "vlans" in dev_args:
                vlans = dev_args.pop("vlans")
                roas = dev_args.pop("roas")
            elif "interfaces" in dev_args:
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


def r1_checker(r1):
    check_commands = ["show ip int br", "show run", "show ip route"]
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


def r1_deployer(r1, error_keywords):
    deployings = []
    deploy_configs = []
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
        r1_deploying_status = "SUCCESS"
    else:
        print("[-] You've got an issue with deploying")
        r1_deploying_status = "FAILED"
    return r1_deploying_status


def check_existing_vlans(dsw1):
    vlans_exist_list = []
    dev_args = dsw1.copy()
    device_name = dev_args.pop("name", dev_args["host"])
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


def check_trunk(devices):
    trunk_list_status = []
    for device in devices:
        dev_args = device.copy()
        device_name = dev_args.pop("name", dev_args["host"])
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
                for interface, vlans in roas.items():
                    output = net_connect.send_command("show interfaces trunk")
                    output_lines = output.splitlines()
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

                    index_allowed = output_lines.index(
                        "Port        Vlans allowed on trunk"
                    )
                    index_allowed += 1
                    if (
                        interface in output_lines[index_allowed]
                        and vlans in output_lines[index_allowed]
                    ):
                        print(f"[+] VLANs {vlans} are allowed")
                        trunk_list_status.append("SUCCESS")
                    else:
                        print(f"[-] VLANs {vlans} aren't allowed")
                        trunk_list_status.append("FAILED")

                    index_active = output_lines.index(
                        "Port        Vlans allowed and active in management domain"
                    )
                    index_active += 1
                    if (
                        interface in output_lines[index_active]
                        and vlans in output_lines[index_active]
                    ):
                        print(f"[+] VLANs {vlans} are active")
                        trunk_list_status.append("SUCCESS")
                    else:
                        print(f"[-] VLANs {vlans} aren't active")
                        trunk_list_status.append("FAILED")

                    index_forwarding = output_lines.index(
                        "Port        Vlans in spanning tree forwarding state and not pruned"
                    )
                    index_forwarding += 1
                    if (
                        interface in output_lines[index_forwarding]
                        and vlans in output_lines[index_forwarding]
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
        and len(trunk_list_status) == 10
    ):
        print("[+] The trunk is configured correctly")
        trunk_status = "SUCCESS"
    else:
        print("[-] Something wrong with trunk")
        trunk_status = "FAILED"
    return trunk_status


def dsw1_checker(dsw1):
    check_commands = ["show run | section int Vlan", "show run int Ethernet3/3"]
    dev_args = dsw1.copy()
    device_name = dev_args.pop("name", dev_args["host"])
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


def configure_dsw1(dsw1, error_keywords):
    deployings = []
    dev_args = dsw1.copy()
    device_name = dev_args.pop("name", dev_args["host"])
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

            # if any(error in make_confs for error in error_keywords):
            #    print("[-] Configs aren't deployed")
            #    deployings.append("FAILED")
            #    for error in error_keywords:
            #        if error in make_confs:
            #            print(f"[!] Your error is {error} !!!!!!!")
            # else:
            #    print("[+] Your configs are deployed")
            #    deployings.append("SUCCESS")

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


def ospf_timer(r1):
    ospf_timer_list = []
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
            output = net_connect.send_command("show ip ospf interface | i Dead")
            output_lines = output.splitlines()
            for line in output_lines:
                ospf_time = line.split()[line.split().index("Dead") + 1].strip(",")
                ospf_timer_list.append(ospf_time)

    except NetmikoAuthenticationException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")

    except NetmikoTimeoutException as e:
        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")

    except ConnectionException as e:
        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")

    ospf_interval = max(ospf_timer_list)
    return ospf_interval


def routing_table_checker(ospf_check_routers, networks):
    status_list = []
    condtions_counter_checker = 0
    for router in ospf_check_routers:
        dev_args = router.copy()
        device_name = dev_args.pop("name", dev_args["host"])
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
                        f"show ip route ospf | i {network}"
                    )
                    if route_output:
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
                            f"show ip route ospf | i {network}"
                        )
                        if route_output:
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
            condtions_counter_checker += 3

        except NetmikoTimeoutException as e:
            print("CONNECTION: FAILED")
            print(f"{device_name} → authentication failed {str(e)}")
            condtions_counter_checker += 3

        except ConnectionException as e:
            print(f"[-] {device_name} connection failed")
            print(f"{device_name} is unreachable {str(e)}")
            condtions_counter_checker += 3

    if (
        all(status == "SUCCESS" for status in status_list)
        and len(status_list) == condtions_counter_checker
    ):
        routing_table_status = "SUCCESS"
    else:
        routing_table_status = "FAILED"
    return routing_table_status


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
    return router_status


# r1_checker(r1)
# dsw1_checker(dsw1)
# vlans_status = check_existing_vlans(dsw1)
# deploying_status = configure_dsw1(dsw1, error_keywords)
# r1_deploying_status = r1_deployer(r1, error_keywords)
trunk_status = check_trunk(switches)
# router_status = subinterfaces_ip_route_checker(r1)
# routing_table_status = routing_table_checker(ospf_check_routers, networks)
# status_list = [
#    vlans_status,
#    deploying_status,
#    r1_deploying_status,
#    trunk_status,
#    router_status,
#    routing_table_status,
# ]
# save_configurations(status_list, devices)
