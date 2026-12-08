#!/usr/bin/python3
from netmiko import ConnectHandler

#
# r1 = {
#    "device_type": "cisco_ios_telnet",
#    "host": "192.168.122.229",
#    "port": "5000",
#    "username": "admin",
#    "password": "admin",
#    "secret": "admin",
#    "fast_cli": False,  # more reliable on slow GNS3 consoles
#    "global_delay_factor": 2,
#    "session_log": "gns3_r1.log",
# }
# r2 = {
#    "device_type": "cisco_ios_telnet",
#    "host": "192.168.122.229",
#    "port": "5001",
#    "username": "admin",
#    "password": "admin",
#    "secret": "admin",
#    "fast_cli": False,  # more reliable on slow GNS3 consoles
#    "global_delay_factor": 2,
#    "session_log": "gns3_r2.log",
# }
#
# r3 = {
#    "device_type": "cisco_ios_telnet",
#    "host": "192.168.122.229",
#    "port": "5002",
#    "username": "admin",
#    "password": "admin",
#    "secret": "admin",
#    "fast_cli": False,  # more reliable on slow GNS3 consoles
#    "global_delay_factor": 2,
# }

# dsw1 = {
#    "device_type": "cisco_ios_telnet",
#    "host": "192.168.122.229",
#    "port": "5007",
#    "username": "",
#    "password": "",
#    "secret": "",
#    "fast_cli": False,  # more reliable on slow GNS3 consoles
#    "global_delay_factor": 2,
# }

dsw2 = {
    "device_type": "cisco_ios_telnet",
    "host": "192.168.122.229",
    "port": "5008",
    "username": "",
    "password": "",
    "secret": "",
    "fast_cli": False,  # more reliable on slow GNS3 consoles
    "global_delay_factor": 2,
}
commands = """enable secret admin
ip domain name boom.bam
username admin  secret admin
ip ssh version 2
interface Ethernet3/3
no switch
ip address dhcp
no cdp enable
no sh

line con 0
logging synchronous
login local
exit
line vty 0 4
logging synchronous
login local
transport input ssh
logging synchronous
login local
transport input ssh
exit
crypto key generate rsa modulus 2048
"""
commands_list = commands.splitlines()

ssh_crypto_key = "crypto key generate rsa modulus 2048"

switches = [dsw2]

for device in switches:
    with ConnectHandler(**device) as net_connect:
        net_connect.enable()
        hostname = net_connect.find_prompt()
        print(hostname)
        make_settings = net_connect.send_config_set(commands_list)
        print(make_settings)
        # print(output)
        # if net_connect.check_config_mode() is True:
        #     print("You are still in config mode")
        # else:
        #     print("You are not in config mode")
        # show_interfaces = net_connect.send_command("show ip int br | i up")
        # show_run = net_connect.send_command("show run | s Loopback10")
        # run_ssh_key = net_connect.send_config_set(ssh_crypto_key)
        # print(run_ssh_key)
        # print(show_run)
        # print(show_interfaces)
