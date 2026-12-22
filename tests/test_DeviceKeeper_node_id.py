from unittest.mock import MagicMock

from ha_mqtt_discoverable import Settings
from paho.mqtt.client import MQTT_ERR_SUCCESS, Client

from DGB.DeviceKeeper import DeviceKeeper
from DGB.DGBContext import DGBContext


def _create_switch(client, unique_id, node_id, identifier):
    context = DGBContext()
    context.device_registry["service"] = "dgb-service"
    keeper = DeviceKeeper(Settings.MQTT(client=client), context)
    keeper.new_device(
        {
            "EntityInfo": {
                "component": "switch",
                "name": "Thermostat",
                "unique_id": unique_id,
                "device": {
                    "name": "Thermostat",
                    "identifiers": identifier,
                    "node_id": node_id,
                },
            }
        }
    )
    return context.get_object(unique_id).dgb_obj


def test_node_id_gives_same_named_devices_distinct_topics():
    client = MagicMock(spec=Client)
    client.subscribe.return_value = (MQTT_ERR_SUCCESS, 1)

    kitchen = _create_switch(
        client, "kitchen_thermostat", "kitchen_thermostat", "kitchen-device"
    )
    bedroom = _create_switch(
        client, "bedroom_thermostat", "bedroom_thermostat", "bedroom-device"
    )

    assert kitchen.config_topic != bedroom.config_topic
    assert kitchen.state_topic != bedroom.state_topic
    assert kitchen.generate_config()["device"]["identifiers"] == "kitchen-device"
    assert bedroom.generate_config()["device"]["identifiers"] == "bedroom-device"
    assert "node_id" not in kitchen.generate_config()["device"]
