from enum import Enum


class ConfigOp(Enum):
  ADD = "add"
  REMOVE = "remove"


class DeviceType(Enum):
    NE = "ne"
    NM = "nm"


class ConfigurationEntry:
    op: ConfigOp
    path: str
    data: str

type Configuration = list[ConfigurationEntry]


type ELEMENT_ID = str  # inventory element id (UUID)
type PTNII = str   # ...
type HOSTNAME = str   # device hostname in ATT format. Example: PST-M-AGG-03
type CLLI11 = str  # device CLLI
type CLLI8 = str   # site CLLI


# Ref: https://drivenets.atlassian.net/wiki/spaces/DAP/pages/6504939541/NM+InfraBuild+-+April+version#NE-device-with--static-IPv6-adddress-on-mgmt0
# There is Always an "irb11" interface on the NMS10 device that is used to connect to the mgmt0 interface of the NE device.
# TODO: write linter to check if: NE -> mgmt0 -> connected to NMS10 device and that NM has an "irb11" interface.
# TODO: does this always have to be NMS10 device?
class MgmtGatewayInfo:
    irb11_ipv6_address: str


class DeviceInfo:
    type: DeviceType
    element_id: ELEMENT_ID
    clli: CLLI11

    # Currently PTNII is not stored in the inventory.  It is present in the EHB
    # file and supposed to be used for updating the inventory - maybe in element
    # table but not sure which column will be used to store this value.
    ptnii: PTNII


def configure_device_ne_interface_mgmt0(device: DeviceInfo, mgmt_gateway: MgmtGatewayInfo) -> Configuration:
    """
    Reference: https://drivenets.atlassian.net/wiki/spaces/DAP/pages/6504939541/NM+InfraBuild+-+April+version#NE-device-with--static-IPv6-adddress-on-mgmt0
 
    In this spec assumption is device PTNII is taken from the
    inventory.element.name but this is yet to be confirmed. For now just require
    PTNII is manually provided in the device info structure.
 
    {
        "op":"remove",
        "path":"/Device[device_name='<inventory.element.id>']", 
        "data":"{\"tags\":[\"DAPTECH\"]}"
    },
    {
        "op":"add",
        "path":"/Device[device_name='<inventory.element.id>']", 
        "data":"{\"system_name\":\"<inventory.element.name>\",\"tags\":[],\"clli\":\"<inventory.element.clli>\"}"
    },
    {
    "op":"add",
    "data":"{\"prefix\":\"::/0\",\"next_hop\": \"<ipv6_address_of_nms10_irb11_interface>\",\"address_family\":\"ipv6\"}",
    "path":"/RoutingInstance[name='mgmt0']/StaticRoute[name='mgmt0_ipv6_default']"
    }    
    """
    assert device.type == DeviceType.NE
    return [
        # Ensure the device is not tagged with DAPTECH
        ConfigurationEntry(
            op=ConfigOp.REMOVE,
            path=f"/Device[device_name='{device.element_id}']",
            data="{\"tags\":[\"DAPTECH\"]}",
        ),
        # Setup the device name and CLLI
        ConfigurationEntry(
            op=ConfigOp.ADD,
            path=f"/Device[device_name='{device.element_id}']",
            data=f"{{\"system_name\":\"{device.ptnii}\",\"tags\":[],\"clli\":\"{device.clli}\"}}"
        ),
        # Add the static route for the default IPv6 address
        ConfigurationEntry(
            op=ConfigOp.ADD,
            path="/RoutingInstance[name='mgmt0']/StaticRoute[name='mgmt0_ipv6_default']",
            data=f"{{\"prefix\":\"::/0\",\"next_hop\": \"{mgmt_gateway.irb11_ipv6_address}\",\"address_family\":\"ipv6\"}}"
        )   
    ]

def configure_interface_mgmt0(device: DeviceInfo) -> Configuration:
    pass

def  network_infra_build(device: DeviceInfo):
    pass
