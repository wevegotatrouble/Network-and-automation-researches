#!/usr/bin/python3
import time

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, ReadTimeout

HOST = "192.168.122.229"
BASE = {
    "device_type": "cisco_ios_telnet",
    "host": HOST,
    "username": "admin",
    "password": "admin",
    "secret": "admin",
    "fast_cli": False,
    "read_timeout_override": 60,  # session prep / slow console
    "conn_timeout": 30,
    "auth_timeout": 30,
}

devices = {
    name: {**BASE, "port": port, "session_log": f"gns3_{name}.log"}
    for name, port in {"r1": 5001, "r2": 5002, "r3": 5003}.items()
}

KEY_CMD = "crypto key generate rsa modulus 2048"


def connect(params, retries=3, delay=5):
    """Retry the connection; GNS3 consoles often need a moment/wake-up."""
    for attempt in range(1, retries + 1):
        try:
            return ConnectHandler(**params)
        except (ReadTimeout, NetmikoTimeoutException) as e:
            print(f"  attempt {attempt}/{retries} failed: {type(e).__name__}")
            time.sleep(delay)
    raise RuntimeError(f"could not connect to {params['host']}:{params['port']}")


def ensure_ssh_key(conn):
    out = conn.send_command("show crypto key mypubkey rsa")
    if "Key name" in out:
        return "RSA key already present, skipping"
    return conn.send_config_set(
        [KEY_CMD],
        read_timeout=300,  # key generation is slow on a 7200
        cmd_verify=False,
    )


for name, params in devices.items():
    print(f"=== {name} ===")
    try:
        with connect(params) as conn:
            conn.enable()
            print(conn.find_prompt())
            print(ensure_ssh_key(conn))
    except Exception as e:
        print(f"  {name} failed: {e}")
        continue  # keep going with the next router
    time.sleep(2)  # let the console settle before the next one
