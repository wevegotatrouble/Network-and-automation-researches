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
    "ospf": {
        "process_id": 10,
        "router_id": "1.1.1.1",
        "expected_neighbors": 1,
        "expected_routes": ["10.0.13.0"],
        "networks": [{"network": "10.0.12.0", "wildcard_mask": "0.0.0.3", "area": 0}],
    },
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
    "ospf": {
        "process_id": 10,
        "router_id": "2.2.2.2",
        "expected_neighbors": 1,
        "expected_routes": ["10.0.12.0"],
        "networks": [{"network": "10.0.13.0", "wildcard_mask": "0.0.0.3", "area": 0}],
    },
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
    "ospf": {
        "process_id": 10,
        "router_id": "3.3.3.3",
        "expected_neighbors": 2,
        "expected_routes": [],
        "networks": [
            {"network": "10.0.12.0", "wildcard_mask": "0.0.0.3", "area": 0},
            {"network": "10.0.13.0", "wildcard_mask": "0.0.0.3", "area": 0},
        ],
    },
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
ver_statuses = []


def ospf_generator(ospf_parameters):
    ospf_settings = []

    ospf_settings.append(f"router ospf {ospf_parameters["process_id"]}")
    ospf_settings.append(f"router-id {ospf_parameters["router_id"]}")
    for network in ospf_parameters["networks"]:
        ospf_settings.append(
            f"network {network["network"]} {network["wildcard_mask"]} area {network["area"]}"
        )

    print("[+] OSPF configs generated")

    return ospf_settings


def ospf_deployer(net_connect, commands):
    error_keywords = [
        "Invalid input",
        "Incomplete command",
        "Error",
        "Aborted",
        "Failed",
    ]

    make_confs = net_connect.send_config_set(commands)
    if any(error in make_confs for error in error_keywords):
        print("[-] Configs aren't deployed")
        deploying_status = "FAILED"
        for error in error_keywords:
            if error in make_confs:
                print(f"[!] Your error is {error} !!!!!!!")
    else:
        print("[+] Your configs are deployed")
        deploying_status = "SUCCESS"

    return deploying_status


def ospf_checker(net_connect, ospf_parameters):
    route_statuses = []
    expected_neighbors = ospf_parameters["expected_neighbors"]
    expected_routes = ospf_parameters["expected_routes"]
    ospf_neighbors_count = 0
    neighbors_ouptput = net_connect.send_command("show ip ospf neighb")
    route_ouptput = net_connect.send_command("show ip route ospf ")
    for line in neighbors_ouptput.splitlines():
        if "FULL" in line:
            ospf_neighbors_count += 1

    if ospf_neighbors_count > 1:
        print(f"[!] Router has {ospf_neighbors_count} neighbors")
    else:
        print(f"[!] Router has {ospf_neighbors_count} neighbor")

    if expected_neighbors == ospf_neighbors_count:
        print(
            f"[+] Router passed verification {ospf_neighbors_count}/{expected_neighbors}"
        )
        neighbors_status = "SUCCESS"
    else:
        print(
            f"[-] Router failed verification {ospf_neighbors_count}/{expected_neighbors}"
        )
        neighbors_status = "FAILED"

    if not expected_routes:
        print("[!] This router hasn't any expected routes")
        route_status = "PASSED"
        route_statuses.append(route_status)
    else:
        for expected_route in expected_routes:
            if expected_route in route_ouptput:
                print(f"[+] Expected route {expected_route} detected")
                route_status = "PASSED"
                route_statuses.append(route_status)
            else:
                print(f"[-] Expected route {expected_route} not detected")
                route_status = "FAILED"
                route_statuses.append(route_status)

    if all(status == "PASSED" for status in route_statuses):
        route_status = "PASSED"
    else:
        route_status = "FAILED"

    if (
        any(route_status == "PASSED" for route_status in route_statuses)
        and neighbors_status == "SUCCESS"
    ):
        # net_connect.save_config()
        print("[+] Router passed verification")
        verificaton_status = "SUCCESS"
    else:
        print("[-] Router didn't pass verification, configs didn't save")
        verificaton_status = "FAILED"

    return (
        ospf_neighbors_count,
        route_status,
        neighbors_status,
        verificaton_status,
        expected_neighbors,
    )


# def ospf_neighbors_checker(net_connect):


def final_reporter(results):
    devices_success = 0
    devices_failed = 0
    print(
        """
=====================================================================
                            FINAL SUMMARY                   
=====================================================================

Device    Deployment        Neighbors       Routes        Save
---------------------------------------------------------------------

    """
    )
    # {
    #                "Device": device_name,
    #                "Connection": "SUCCESS",
    #                "Deployment": deploying_status,
    #                "Neighbors": ospf_neighbors_count,
    #                "Expected Neighbors": expected_neighbors,
    #                "Save Status": save_status,
    #                "Neighbors Status": neighbors_status,
    #                "Route Status": route_status,
    #            }
    for result in results:
        if result["Save Status"] == "SUCCESS":
            devices_success += 1
        else:
            devices_failed += 1
        print(
            f"{result["Device"]:<8}{result["Deployment"]:^15}{result["Neighbors"]:>10}/{result["Expected Neighbors"]}{result["Route Status"]:>15}{result["Save Status"]:>15}"
        )

    print(
        f"""
---------------------------------------------------------------------
Devices successfull:    {devices_success}
Devices failed:         {devices_failed}

    """
    )

    if devices_failed > 0:
        print(
            """
RESULT LAB 8: COMPLETED WITH ERRORS 
=====================================================================
        """
        )
    else:
        print(
            """
RESULT LAB 8: COMPLETED SUCCESSFULLY
=====================================================================
        """
        )


def save_checker(ver_statuses, devices):
    save_statuses = []
    for status in ver_statuses:
        for hostname, v_status in status.items():
            if v_status == "SUCCESS":
                print(f"[+] {hostname} verifications status satisfied for saving")

                for device in devices:
                    dev_args = device.copy()
                    device_name = dev_args.pop("name", dev_args["host"])
                    interfaces = dev_args.pop("interfaces")
                    ospf_parameters = dev_args.pop("ospf")
                    if device_name == hostname:
                        print(f"Connecting to {device_name}....")
                        try:
                            with ConnectHandler(**dev_args) as net_connect:
                                net_connect.enable()
                                net_connect.save_config()
                                print("[+] Configs saved")
                                save_status = {
                                    "Device": hostname,
                                    "Save Status": "SUCCESS",
                                }
                                save_statuses.append(save_status)

                        except NetmikoAuthenticationException as e:
                            print("CONNECTION: FAILED")
                            print(f"{device_name} → authentication failed {str(e)}")
                            save_status = {"Device": hostname, "Save Status": "FAILED"}
                            save_statuses.append(save_status)

                            continue

                        except NetmikoTimeoutException as e:
                            print(f"{device_name} → authentication failed {str(e)}")
                            save_status = {"Device": hostname, "Save Status": "FAILED"}
                            save_statuses.append(save_status)
                            continue
                        except ConnectionException as e:
                            print(f"[-] {device_name} connection failed")
                            print(f"{device_name} is unreachable {str(e)}")
                            save_status = {"Device": hostname, "Save Status": "FAILED"}
                            save_statuses.append(save_status)
                            continue

                    # else:
                    #    print("[-] Cannot find the device in the inventory")
            else:
                print(f"[-] {hostname} verifications status not satisfied for saving")
                print(f"[-] {hostname} Configs not saved")
                save_status = {"Device": hostname, "Save Status": "FAILED"}
                save_statuses.append(save_status)

            if not save_statuses:
                save_status = {"Device": hostname, "Save Status": "FAILED"}
                save_statuses.append(save_status)
    return save_statuses


for device in devices:
    dev_args = device.copy()
    device_name = dev_args.pop("name", dev_args["host"])
    interfaces = dev_args.pop("interfaces")
    ospf_parameters = dev_args.pop("ospf")
    print(f"Connecting to {device_name}....")
    try:
        with ConnectHandler(**dev_args) as net_connect:
            net_connect.enable()
            print(device_name)
            print("[+] Connection established")
            # print(ospf_parameters)
            commands = ospf_generator(ospf_parameters)
            # print(commands)
            deploying_status = ospf_deployer(net_connect, commands)
            if device_name == "R1":
                print("[!] Waiting for OSPF connection be established")
                # time.sleep(40)
            (
                ospf_neighbors_count,
                route_status,
                neighbors_status,
                verificaton_status,
                expected_neighbors,
            ) = ospf_checker(net_connect, ospf_parameters)

            ver_status = {device_name: verificaton_status}
            ver_statuses.append(ver_status)

            result = {
                "Device": device_name,
                "Connection": "SUCCESS",
                "Deployment": deploying_status,
                "Neighbors": ospf_neighbors_count,
                "Expected Neighbors": expected_neighbors,
                "Verification Status": verificaton_status,
                "Neighbors Status": neighbors_status,
                "Route Status": route_status,
            }

            results.append(result)

    except NetmikoAuthenticationException as e:

        result = {
            "Device": device_name,
            "Connection": "SUCCESS",
            "Deployment": "FAILED",
            "Neighbors": "FAILED",
            "Expected Neighbors": "FAILED",
            "Verification Status": "FAILED",
            "Neighbors Status": "FAILED",
            "Route Status": "FAILED",
        }

        results.append(result)

        ver_status = {device_name: "FAILED"}
        ver_statuses.append(ver_status)

        print("CONNECTION: FAILED")
        print(f"{device_name} → authentication failed {str(e)}")
        continue

    except NetmikoTimeoutException as e:

        result = {
            "Device": device_name,
            "Connection": "SUCCESS",
            "Deployment": "FAILED",
            "Neighbors": "FAILED",
            "Expected Neighbors": "FAILED",
            "Verification Status": "FAILED",
            "Neighbors Status": "FAILED",
            "Route Status": "FAILED",
        }

        results.append(result)

        ver_status = {device_name: "FAILED"}
        ver_statuses.append(ver_status)

        print(f"{device_name} → authentication failed {str(e)}")
        continue
    except ConnectionException as e:

        result = {
            "Device": device_name,
            "Connection": "SUCCESS",
            "Deployment": "FAILED",
            "Neighbors": "FAILED",
            "Expected Neighbors": "FAILED",
            "Verification Status": "FAILED",
            "Neighbors Status": "FAILED",
            "Route Status": "FAILED",
        }

        results.append(result)

        ver_status = {device_name: "FAILED"}
        ver_statuses.append(ver_status)

        print(f"[-] {device_name} connection failed")
        print(f"{device_name} is unreachable {str(e)}")
        continue

save_statuses = save_checker(ver_statuses, devices)
# print(save_statuses)
updated_results = []
for result, save_status in zip(results, save_statuses):
    result.update(save_status)
    updated_results.append(result)
# print(updated_results)
final_reporter(updated_results)
