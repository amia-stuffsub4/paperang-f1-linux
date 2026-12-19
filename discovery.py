"""Browse local F1 advertisements. No subnet probing or stored device IDs."""
import ipaddress
import json
from pathlib import Path
import re
import subprocess
import sys


def is_f1(name):
    return bool(re.match(r"^paperang[ _-]+f1(?:$|[ _(\-])", name, re.I))


def browse():
    import dbus
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib

    bus = dbus.SystemBus(private=True, mainloop=DBusGMainLoop())
    service = "org.freedesktop.Avahi"
    server = dbus.Interface(bus.get_object(service, "/"), service + ".Server")
    path = server.ServiceBrowserNew(-1, 0, "_paperang._tcp", "local", 0)
    browser = dbus.Interface(bus.get_object(service, path), service + ".ServiceBrowser")
    candidates = set()
    loop = GLib.MainLoop()

    def found(interface, protocol, name, kind, domain, flags):
        if is_f1(name):
            candidates.add((interface, protocol, name, kind, domain))

    browser.connect_to_signal("ItemNew", found)
    GLib.timeout_add(2700, loop.quit)
    loop.run()
    browser.Free()
    devices = {}
    for entry in sorted(candidates):
        try:
            record = server.ResolveService(*entry, 0, 0, timeout=3)
            if record[8] == 631:
                devices[str(ipaddress.IPv4Address(str(record[7])))] = str(entry[2])
        except (dbus.DBusException, ValueError):
            continue
    bus.close()
    return sorted(devices.items())


def find_devices(host=None):
    if host:
        return [(str(ipaddress.IPv4Address(host)), "Paperang F1")]
    # Keep the discovery GLib loop separate from the GTK main loop.
    run = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                         capture_output=True, text=True, timeout=20)
    if run.returncode:
        raise RuntimeError("无法使用 Avahi，请检查 avahi-daemon 或通过 --host 指定地址")
    return json.loads(run.stdout)


def bt_address(address=None):
    if address:
        if not re.fullmatch(r"(?:[\da-fA-F]{2}:){5}[\da-fA-F]{2}", address):
            raise ValueError("蓝牙地址格式错误")
        return address
    result = subprocess.run(["bluetoothctl", "devices"], capture_output=True,
                            check=True, text=True, timeout=8)
    matches = {parts[1] for line in result.stdout.splitlines()
               if len(parts := line.split(maxsplit=2)) == 3
               and parts[0] == "Device" and is_f1(parts[2])}
    if len(matches) != 1:
        raise ValueError("请先在系统蓝牙中搜索 F1，或用 --bluetooth 指定地址")
    return bt_address(matches.pop())


if __name__ == "__main__":
    print(json.dumps(browse()))
