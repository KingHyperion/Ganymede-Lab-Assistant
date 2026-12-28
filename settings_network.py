import socket
from nicegui import ui
from store import read_settings_file, write_settings_file

default_port = 8080
lowest_port = 1024
highest_port = 65535
blocked_ports = (1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060, 5061, 6000, 6566)
blocked_ports += (6665, 6666, 6667, 6668, 6669, 6679, 6697, 10080)


def is_valid_port(port):
    if not isinstance(port, int):
        return False
    return lowest_port <= port <= highest_port and port not in blocked_ports


def get_network():
    saved = read_settings_file()
    port = saved.get("port", default_port)
    if not is_valid_port(port):
        port = default_port
    return saved.get("lan_access") is True, port


def get_host(lan_access):
    return "0.0.0.0" if lan_access else "127.0.0.1"


def port_is_free(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as test_socket:
        try:
            test_socket.bind((host, port))
        except OSError:
            return False
    return True


def get_lan_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as test_socket:
        try:
            test_socket.connect(("10.255.255.255", 1))
            return test_socket.getsockname()[0]
        except OSError:
            return "this-computer's-IP"


def is_host_computer():
    return ui.context.client.ip in ("127.0.0.1", "::1")


def build_network_section():
    lan_access, port = get_network()

    ui.label("Network").classes("text-lg font-bold")
    lan_switch = ui.switch("Allow other devices on my network", value=lan_access)
    ui.label(
        "There is no password: anyone on your network can view and edit your dashboard."
    ).classes("text-sm text-gray-400")
    port_input = (
        ui.number(label="Port", value=port, format="%d").props("dark").classes("w-full")
    )
    ui.button(
        "Save network settings", icon="save", on_click=lambda: save_network()
    ).classes("bg-purple-600 text-white mt-2")
    ui.label("Changes apply after you stop and restart the app.").classes(
        "text-xs text-gray-500"
    )
    if lan_access:
        ui.label(f"Other devices: http://{get_lan_ip()}:{port}").classes(
            "text-sm font-mono break-all"
        )

    def save_network():
        value = port_input.value
        if value is None or value != int(value) or not is_valid_port(int(value)):
            ui.notify(
                "Pick a whole number from 1024 to 65535 (some are blocked by browsers).",
                color="negative",
            )
            return
        data = read_settings_file()
        data["lan_access"] = lan_switch.value
        data["port"] = int(value)
        write_settings_file(data)
        ui.notify("Saved. Restart the app to apply.", color="positive")
