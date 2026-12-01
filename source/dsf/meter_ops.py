"""API operations of the energy meters (Tuya): meter.get / search / test / save / cloud / forget / settings (handlers/consumption_meter.py).
api_ops registers them through build(H, hex): its function that calls a handler and its encoding of a key.
"""
from workshop_api import READ, WRITE, Arg, Op


def build(H, _hex):
    S, B, O = "str", "bool", "obj"
    a = Arg
    d_meter_key = "Key of the meter (empty: the main one, the one that feeds the system)."
    d_tuya_id = "Tuya device id of the meter."
    d_tuya_ip = "IP address of the meter on the local network, for example 192.168.1.50."
    d_tuya_ver = "Tuya protocol version of the meter: 3.1, 3.2, 3.3, 3.4 or 3.5 (default 3.3)."
    return [
        Op("meter.get", H("consumption_meter", {}, {"meter": "M"}), READ,
           {"meter": a(S, desc="Key of a meter. Accepted, but the answer always lists every meter.")},
           "Returns the configured energy meters (Tuya) with their settings and the order in which the power off cuts them; local keys are masked."),
        Op("meter.search", H("consumption_meter", {"C": "search"}), READ, {},
           "Scans the local network for Tuya devices (about 8 seconds) and lists their IP, id and version, and which meter already uses each one.", slow=True),
        Op("meter.test", H("consumption_meter", {"C": "test"}, {"meter": "M", "id": "I", "ip": "H", "key": "K", "version": "V"}, xf={"key": _hex}), READ,
           {"meter": a(S, desc="Key of the meter being edited (empty: the main one); its saved local key is used when key is empty and the id is the same."),
            "id": a(S, desc=d_tuya_id), "ip": a(S, desc=d_tuya_ip),
            "key": a(S, desc="Local key of the device as text (empty: keep the saved one)."), "version": a(S, desc=d_tuya_ver)},
           "Tries to read a Tuya meter with the given data (power, voltage, current, energy) without saving anything.", slow=True),
        Op("meter.save", H("consumption_meter", {"C": "save"}, {"meter": "M", "id": "I", "ip": "H", "key": "K", "version": "V", "name": "N"},
                           xf={"key": _hex}), WRITE,
           {"meter": a(S, desc="Key of the meter to add or change (empty: the main one)."),
            "id": a(S, desc=d_tuya_id), "ip": a(S, desc=d_tuya_ip),
            "key": a(S, desc="Local key of the device as text (empty: keep the saved one when the id is the same)."), "version": a(S, desc=d_tuya_ver),
            "name": a(S, desc="Name shown for the meter (a new meter without a name uses its key).")},
           "Tries the meter and, only if it answers, saves it (adds a meter or changes one, keeping its kWh history continuous). Logged in Activity.",
           slow=True),
        Op("meter.cloud", H("consumption_meter", {"C": "cloud"},
                            {"access_id": "I", "secret": "K", "region": "R", "name": "N", "account": "A", "forget": "F"}, xf={"secret": _hex}),
           WRITE,
           {"access_id": a(S, desc="Access ID (Client ID) of a Tuya cloud project, to add or change that account."),
            "secret": a(S, desc="Access Secret (Client Secret) of the project, with access_id."),
            "region": a(S, choices=("us", "us-e", "eu", "eu-w", "cn", "in"), desc="Data center of the project being added (default us)."),
            "name": a(S, desc="Name shown for the account being added (default: its masked Access ID)."),
            "account": a(S, desc="Account to remove, as the answer names it."),
            "forget": a(B, desc="true removes the account given in account.")},
           "Adds, removes or lists Tuya cloud accounts: answers the devices of all of them (name and id, never a key) so meter.test and meter.save can "
           "use a listed device without its local key; says which are already meters and which were paired again. An account is saved only when it "
           "answers.", slow=True),
        Op("meter.forget", H("consumption_meter", {"C": "forget"}, {"meter": "M"}), WRITE, {"meter": a(S, desc="Key of the meter to remove (empty: the main one).")},
           "Removes a meter from the configuration (another one becomes the main one if needed); the saved readings are kept. Logged in Activity."),
        Op("meter.settings", H("consumption_meter", {"C": "settings"}, {"meter": "M", "changes": "J"}), WRITE,
           {"meter": a(S, desc=d_meter_key),
            "changes": a(O, True, desc="Any of: nombre, inside_of (key of the meter it is part of, or null), feeds_pi (feeds the system: cut last), "
                                       "corta (cut by the power off), orden (cut order, lower first), vigila (null or {calentador, threshold_w, cortar}: "
                                       "alarm when it draws power with that heater off).")},
           "Changes the settings of one meter: name, parent meter, whether it feeds the system, whether the power off cuts it, cut order and watched heater. "
           "Logged in Activity."),
    ]
